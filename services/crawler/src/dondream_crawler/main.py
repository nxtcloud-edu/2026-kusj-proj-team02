import hashlib
import json
import logging
import math
import os
from pathlib import Path
import boto3
from botocore.config import Config
import httpx
import pymysql
from urllib.parse import urlsplit, unquote, urljoin
from uuid import uuid4

from .content import chunks, clean_html, require_official_document_text, PIPELINE_VERSION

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


def fetch_page(url: str, allowed_hosts: set[str]):
    for _ in range(4):
        parsed = urlsplit(url)
        if parsed.scheme != 'https' or parsed.hostname not in allowed_hosts or parsed.username or parsed.port not in (None, 443):
            raise ValueError('source or redirect outside official HTTPS allowlist')
        response = httpx.get(url, headers={'User-Agent': USER_AGENT}, follow_redirects=False, timeout=15)
        if response.status_code in (301, 302, 303, 307, 308):
            url = urljoin(url, response.headers['location'])
            continue
        response.raise_for_status()
        if len(response.text) > 2_000_000:
            raise ValueError('official page exceeds size budget')
        return response
    raise ValueError('too many official redirects')


def embedding(client, model_id: str, text: str) -> list[float]:
    response = client.invoke_model(modelId=model_id, body=json.dumps({"inputText": text, "dimensions": 1024, "normalize": True}))
    vector = json.loads(response["body"].read())["embedding"]
    if not isinstance(vector, list) or len(vector) != 1024 or any(type(x) not in (float, int) or not math.isfinite(x) for x in vector) or not math.hypot(*vector):
        raise ValueError('invalid embedding')
    return vector


def crawl(*, local_text=False) -> None:
    if local_text and urlsplit(os.environ["DATABASE_URL"]).hostname not in ("127.0.0.1","localhost"):
        raise RuntimeError("local text import requires loopback MySQL")
    model_id = os.getenv("BEDROCK_EMBEDDING_MODEL_ID", "amazon.titan-embed-text-v2:0")
    region = os.getenv("AWS_REGION", "us-east-1")
    bedrock = None if local_text else boto3.client("bedrock-runtime", region_name=region, config=Config(connect_timeout=2, read_timeout=10, retries={"total_max_attempts": 1}))
    if local_text:
        model_id = "local-text-only"
    catalog = [row for row in json.loads(CATALOG.read_text(encoding="utf-8"))
               if row.get("mode", "crawl") == "crawl"]
    with connect_database() as conn, conn.cursor() as cursor:
        cursor.execute("SELECT GET_LOCK('dondream_crawler',0)")
        if cursor.fetchone()[0] != 1:
            raise RuntimeError('crawler already running')
        cursor.execute("UPDATE crawl_runs SET status='failed', finished_at=NOW(), details=JSON_OBJECT('reason','interrupted') WHERE status='running'")
        run_id = str(uuid4())
        cursor.execute("INSERT INTO crawl_runs (id, status) VALUES (%s, 'running')", (run_id,))
        conn.commit()
        changed = errors = embedded = 0
        allowed_hosts = {urlsplit(source['url']).hostname for source in catalog}
        for source in catalog:
            try:
                response = fetch_page(source['url'], allowed_hosts)
                text = require_official_document_text(clean_html(response.text, source['url']))
                sections = chunks(text)
                digest = hashlib.sha256((PIPELINE_VERSION + ':' + model_id + ':1024:' + text).encode('utf-8')).hexdigest()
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
                for index, content in enumerate(sections):
                    vector = None if local_text else embedding(bedrock, model_id, content)
                    embedded += int(vector is not None)
                    cursor.execute(
                        "INSERT INTO document_chunks (document_id, chunk_index, content, embedding) VALUES (%s, %s, %s, %s)",
                        (document_id, index, content, json.dumps(vector) if vector is not None else None),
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
            "UPDATE crawl_runs SET finished_at = now(), status = %s, discovered_count = %s, changed_count = %s, error_count = %s, details = %s WHERE id = %s",
            (status, len(catalog), changed, errors, json.dumps({"pipeline": PIPELINE_VERSION, "model": model_id, "embeddedChunks": embedded}), run_id),
        )
        conn.commit()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--local-text", action="store_true")
    args = parser.parse_args()
    if args.local_text:
        from dotenv import load_dotenv
        from pathlib import Path
        load_dotenv(Path(__file__).resolve().parents[3] / "api/.env")
    crawl(local_text=args.local_text)
