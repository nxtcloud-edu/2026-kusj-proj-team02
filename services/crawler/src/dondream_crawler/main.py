import hashlib
import json
import logging
import os
from pathlib import Path
import boto3
import httpx
import psycopg

from .content import chunks, clean_html

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
LOGGER = logging.getLogger("campus-fit-crawler")
CATALOG = Path(__file__).with_name("sources.json")
USER_AGENT = "CampusFitBot/0.1 (student research project; official sources only)"


def database_url() -> str:
    configured = os.getenv("DATABASE_URL")
    if configured:
        return configured
    secret_arn = os.getenv("DATABASE_SECRET_ARN")
    if not secret_arn:
        raise RuntimeError("DATABASE_URL or DATABASE_SECRET_ARN is required")
    region = os.getenv("AWS_REGION", "ap-northeast-2")
    secret = boto3.client("secretsmanager", region_name=region).get_secret_value(SecretId=secret_arn)
    data = json.loads(secret["SecretString"])
    return f"postgresql://{data['username']}:{data['password']}@{data['host']}:{data['port']}/{data.get('dbname', 'campusfit')}"


def embedding(client, model_id: str, text: str) -> list[float]:
    response = client.invoke_model(modelId=model_id, body=json.dumps({"inputText": text, "dimensions": 1024, "normalize": True}))
    return json.loads(response["body"].read())["embedding"]


def crawl() -> None:
    connection_url = database_url()
    model_id = os.getenv("BEDROCK_EMBEDDING_MODEL_ID", "amazon.titan-embed-text-v2:0")
    region = os.getenv("AWS_REGION", "ap-northeast-2")
    bedrock = boto3.client("bedrock-runtime", region_name=region)
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    with psycopg.connect(connection_url) as conn:
        run_id = conn.execute("INSERT INTO crawl_runs (status) VALUES ('running') RETURNING id").fetchone()[0]
        changed = errors = 0
        for source in catalog:
            try:
                response = httpx.get(source["url"], headers={"User-Agent": USER_AGENT}, follow_redirects=True, timeout=25)
                response.raise_for_status()
                text = clean_html(response.text)
                digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
                benefit_id = conn.execute("SELECT id FROM benefit_programs WHERE slug = %s", (source["benefit_slug"],)).fetchone()[0]
                row = conn.execute(
                    """INSERT INTO source_documents (benefit_id, source_url, title, content_hash, raw_text, http_status)
                       VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (source_url, content_hash) DO NOTHING RETURNING id""",
                    (benefit_id, source["url"], source["title"], digest, text, response.status_code),
                ).fetchone()
                if not row:
                    LOGGER.info("unchanged: %s", source["url"])
                    continue
                document_id, changed = row[0], changed + 1
                for index, content in enumerate(chunks(text)):
                    vector = embedding(bedrock, model_id, content)
                    conn.execute(
                        "INSERT INTO document_chunks (document_id, chunk_index, content, embedding) VALUES (%s, %s, %s, %s::vector)",
                        (document_id, index, content, json.dumps(vector)),
                    )
                LOGGER.info("updated: %s", source["url"])
            except Exception:
                errors += 1
                LOGGER.exception("crawl failed: %s", source["url"])
        status = "succeeded" if errors == 0 else "partial" if changed else "failed"
        conn.execute(
            "UPDATE crawl_runs SET finished_at = now(), status = %s, discovered_count = %s, changed_count = %s, error_count = %s WHERE id = %s",
            (status, len(catalog), changed, errors, run_id),
        )
        conn.commit()


if __name__ == "__main__":
    crawl()
