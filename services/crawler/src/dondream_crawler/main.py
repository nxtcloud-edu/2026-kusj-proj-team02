import hashlib
import json
import logging
import os
from pathlib import Path
import boto3
import httpx
import pymysql
from urllib.parse import urlsplit, unquote
from uuid import uuid4

from .content import chunks, clean_html

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
LOGGER = logging.getLogger("campus-fit-crawler")
CATALOG = Path(__file__).with_name("sources.json")
USER_AGENT = "CampusFitBot/0.1 (student research project; official sources only)"


def connect_database():
    url = urlsplit(os.environ["DATABASE_URL"])
    ca = os.getenv("DATABASE_SSL_CA", "")
    if url.scheme != "mysql" or not url.hostname or not url.path.strip('/'):
        raise RuntimeError("a MySQL DATABASE_URL is required")
    if url.hostname not in {"localhost", "127.0.0.1", "db"} and not ca:
        raise RuntimeError("DATABASE_SSL_CA is required for remote MySQL")
    return pymysql.connect(host=url.hostname, port=url.port or 3306,
        user=unquote(url.username or ''), password=unquote(url.password or ''),
        database=url.path.lstrip('/'), charset="utf8mb4", connect_timeout=5,
        read_timeout=30, write_timeout=30, ssl_ca=ca or None,
        ssl_verify_cert=bool(ca), ssl_verify_identity=bool(ca))


def embedding(client, model_id: str, text: str) -> list[float]:
    response = client.invoke_model(modelId=model_id, body=json.dumps({"inputText": text, "dimensions": 1024, "normalize": True}))
    return json.loads(response["body"].read())["embedding"]


def crawl() -> None:
    model_id = os.getenv("BEDROCK_EMBEDDING_MODEL_ID", "amazon.titan-embed-text-v2:0")
    region = os.getenv("AWS_REGION", "us-east-1")
    bedrock = boto3.client("bedrock-runtime", region_name=region)
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    with connect_database() as conn, conn.cursor() as cursor:
        run_id = str(uuid4())
        cursor.execute("INSERT INTO crawl_runs (id, status) VALUES (%s, 'running')", (run_id,))
        conn.commit()
        changed = errors = 0
        for source in catalog:
            try:
                response = httpx.get(source["url"], headers={"User-Agent": USER_AGENT}, follow_redirects=True, timeout=25)
                response.raise_for_status()
                text = clean_html(response.text)
                digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
                cursor.execute("SELECT id FROM benefit_programs WHERE slug = %s", (source["benefit_slug"],))
                benefit_id = cursor.fetchone()[0]
                cursor.execute("SELECT id FROM source_documents WHERE source_url=%s AND content_hash=%s", (source["url"], digest))
                existing = cursor.fetchone()
                if existing:
                    cursor.execute("UPDATE source_documents SET fetched_at=CURRENT_TIMESTAMP(6) WHERE id=%s", (existing[0],))
                    conn.commit()
                    LOGGER.info("unchanged: %s", source["url"])
                    continue
                document_id = str(uuid4())
                cursor.execute(
                    """INSERT INTO source_documents (id, benefit_id, source_url, title, content_hash, raw_text, http_status)
                       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                    (document_id, benefit_id, source["url"], source["title"], digest, text, response.status_code),
                )
                for index, content in enumerate(chunks(text)):
                    vector = embedding(bedrock, model_id, content)
                    cursor.execute(
                        "INSERT INTO document_chunks (document_id, chunk_index, content, embedding) VALUES (%s, %s, %s, %s)",
                        (document_id, index, content, json.dumps(vector)),
                    )
                conn.commit()
                changed += 1
                LOGGER.info("updated: %s", source["url"])
            except Exception:
                conn.rollback()
                errors += 1
                LOGGER.error("crawl failed: %s", source["url"])
        status = "succeeded" if errors == 0 else "partial" if changed else "failed"
        cursor.execute(
            "UPDATE crawl_runs SET finished_at = now(), status = %s, discovered_count = %s, changed_count = %s, error_count = %s WHERE id = %s",
            (status, len(catalog), changed, errors, run_id),
        )
        conn.commit()


if __name__ == "__main__":
    crawl()
