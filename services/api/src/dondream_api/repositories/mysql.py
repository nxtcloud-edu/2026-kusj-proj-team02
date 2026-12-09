"""MySQL catalog; exact cosine search over the latest official source chunks."""
import json
import math
from datetime import date
from contextlib import contextmanager
from urllib.parse import urlsplit, unquote

import pymysql
from pymysql.cursors import DictCursor, SSDictCursor
from ..core.config import get_settings


@contextmanager
def connection():
    settings = get_settings()
    url = urlsplit(settings.database_url)
    if url.scheme != "mysql" or not url.hostname or not url.path.strip('/'):
        raise RuntimeError("DATABASE_URL must be mysql://user:password@host:3306/database")
    local = url.hostname in {"localhost", "127.0.0.1", "db"}
    if not local and not settings.database_ssl_ca:
        raise RuntimeError("DATABASE_SSL_CA is required for remote MySQL")
    conn = pymysql.connect(host=url.hostname, port=url.port or 3306,
        user=unquote(url.username or ''), password=unquote(url.password or ''),
        database=url.path.lstrip('/'), charset="utf8mb4", cursorclass=DictCursor,
        connect_timeout=5, read_timeout=30, write_timeout=30,
        ssl_ca=settings.database_ssl_ca or None,
        ssl_verify_cert=bool(settings.database_ssl_ca), ssl_verify_identity=bool(settings.database_ssl_ca))
    try:
        yield conn
    finally:
        conn.close()


def read_catalog(cursor) -> list[dict]:
    cursor.execute("""SELECT slug AS id, name, provider, category, summary, benefit_text AS benefit,
        application_period AS period, CAST(verified_at AS CHAR) AS verifiedAt,
        official_url AS officialUrl, apply_url AS applyUrl, documents,
        eligibility_rules AS rules, manual_checks AS manualChecks, source_note AS sourceNote
        FROM benefit_programs WHERE is_active = TRUE ORDER BY name""")
    rows = list(cursor.fetchall())
    for row in rows:
        for field in ("period", "documents", "rules", "manualChecks"):
            row[field] = json.loads(row[field])
        # Cross-field validation without RDS SUPER/trigger/parameter-group changes.
        period = row['period']
        if period['type'] == 'range':
            if date.fromisoformat(period['start']) > date.fromisoformat(period['end']):
                raise ValueError('reversed application period')
        for rule in row['rules']:
            if rule['op'] == 'between' and rule['value'][0] > rule['value'][1]:
                raise ValueError('reversed rule interval')
    return rows


def list_active_benefits() -> list[dict]:
    with connection() as conn, conn.cursor() as cursor:
        return read_catalog(cursor)


def normalized(vector):
    if not isinstance(vector, list) or len(vector) != 1024:
        raise ValueError("embedding must have 1024 dimensions")
    if any(type(x) not in (int, float) or not math.isfinite(x) for x in vector):
        raise ValueError("embedding must contain finite numbers")
    norm = math.hypot(*vector)
    if not norm or not math.isfinite(norm):
        raise ValueError("embedding norm must be finite and nonzero")
    return [x / norm for x in vector]


def select_hits(rows, vector, threshold, top_k):
    query = normalized(vector)
    # At most two candidates per benefit; stream the embeddings instead of retaining the corpus.
    groups = {}
    for row in rows:
        embedding = normalized(json.loads(row["embedding"]))
        score = min(1.0, sum(a * b for a, b in zip(query, embedding)))
        if score < threshold:
            continue
        hit = {k: v for k, v in row.items() if k != "embedding"}
        hit["score"] = score
        candidates = groups.setdefault(hit["benefitSlug"], [])
        candidates.append(hit)
        candidates.sort(key=lambda h: (-h["score"], h["chunkId"]))
        unique = []
        for candidate in candidates:
            if candidate["excerpt"] not in {h["excerpt"] for h in unique}:
                unique.append(candidate)
        groups[hit["benefitSlug"]] = unique[:2]
    return sorted([h for group in groups.values() for h in group],
                  key=lambda h: (-h["score"], h["benefitSlug"], h["chunkId"]))[:top_k]


def semantic_search(vector: list[float]) -> list[dict]:
    settings = get_settings()
    with connection() as conn, conn.cursor(SSDictCursor) as cursor:
        cursor.execute("""WITH official AS (
            SELECT bp.slug, sd.*, ROW_NUMBER() OVER (
                PARTITION BY bp.id ORDER BY sd.fetched_at DESC, sd.id) AS position
            FROM benefit_programs bp JOIN source_documents sd ON sd.benefit_id = bp.id
            WHERE bp.is_active AND sd.source_url = bp.official_url AND sd.http_status BETWEEN 200 AND 299
        ) SELECT official.slug AS benefitSlug, official.title, official.source_url AS sourceUrl,
            LEFT(dc.content,650) AS excerpt, dc.id AS chunkId,
            official.fetched_at AS fetchedAt, dc.embedding
          FROM official JOIN document_chunks dc ON dc.document_id = official.id
          WHERE official.position = 1 AND dc.embedding IS NOT NULL AND TRIM(dc.content) <> ''""")
        return select_hits(cursor, vector, settings.similarity_threshold, settings.search_top_k)
