import hashlib
import json
import logging
import os
from pathlib import Path
import boto3
import httpx
import psycopg
from bs4 import BeautifulSoup

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
LOGGER = logging.getLogger("campus-fit-crawler")
CATALOG = Path(__file__).with_name("sources.json")
USER_AGENT = "CampusFitBot/0.1 (student research project; official sources only)"


def clean_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "noscript"]):
        tag.decompose()
    return "\n".join(line.strip() for line in soup.get_text("\n").splitlines() if line.strip())


def chunks(text: str, size: int = 900, overlap: int = 120) -> list[str]:
    result, start = [], 0
    while start < len(text):
        result.append(text[start:start + size])
        start += size - overlap
    return result[:80]


def embedding(client, model_id: str, text: str) -> list[float]:
    response = client.invoke_model(modelId=model_id, body=json.dumps({"inputText": text, "dimensions": 1024, "normalize": True}))
    return json.loads(response["body"].read())["embedding"]


def crawl() -> None:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        from app.db import _database_url
        database_url = _database_url()
    model_id = os.getenv("BEDROCK_EMBEDDING_MODEL_ID", "amazon.titan-embed-text-v2:0")
    region = os.getenv("AWS_REGION", "ap-northeast-2")
    bedrock = boto3.client("bedrock-runtime", region_name=region)
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    with psycopg.connect(database_url) as conn:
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
