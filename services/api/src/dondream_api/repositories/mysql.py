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
        eligibility_rules AS rules, manual_checks AS manualChecks, source_note AS sourceNote, regions, guide
        FROM benefit_programs WHERE is_active = TRUE ORDER BY name""")
    rows = list(cursor.fetchall())
    for row in rows:
        for field in ("period", "documents", "rules", "manualChecks", "regions"):
            row[field] = json.loads(row[field])
        if (not isinstance(row["regions"], list) or not row["regions"]
                or any(region not in {"national", "seoul", "sejong"} for region in row["regions"])):
            raise ValueError("benefit regions must contain national, seoul, or sejong")
        row["guide"] = json.loads(row["guide"]) if row.get("guide") else {}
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


def official_context(benefit_slugs: list[str]) -> list[dict]:
    """Return up to two short chunks from each benefit's latest current official source."""
    slugs = list(dict.fromkeys(slug for slug in benefit_slugs if isinstance(slug, str) and slug))[:10]
    if not slugs:
        return []
    placeholders = ",".join(["%s"] * len(slugs))
    query = f"""WITH versioned_documents AS (
          SELECT bp.slug, sd.id AS document_id, sd.title, sd.source_url, sd.fetched_at,
            ROW_NUMBER() OVER (PARTITION BY bp.id ORDER BY sd.fetched_at DESC, sd.id) AS document_rank
          FROM benefit_programs bp JOIN source_documents sd ON sd.benefit_id = bp.id
          WHERE bp.is_active AND bp.slug IN ({placeholders})
            AND sd.source_url = bp.official_url AND sd.http_status BETWEEN 200 AND 299
        ), current_documents AS (
          SELECT slug, document_id, title, source_url, fetched_at
          FROM versioned_documents WHERE document_rank = 1
        ), ranked_chunks AS (
          SELECT current_documents.slug, current_documents.title, current_documents.source_url,
            current_documents.fetched_at, dc.id AS chunk_id, dc.content, dc.chunk_index,
            ROW_NUMBER() OVER (PARTITION BY current_documents.slug ORDER BY dc.chunk_index, dc.id) AS chunk_rank
          FROM current_documents JOIN document_chunks dc ON dc.document_id = current_documents.document_id
          WHERE TRIM(dc.content) <> ''
        )
        SELECT slug AS benefitSlug, CAST(chunk_id AS CHAR) AS chunkId, title,
          source_url AS sourceUrl, LEFT(content, 650) AS excerpt,
          DATE_FORMAT(fetched_at, '%%Y-%%m-%%dT%%H:%%i:%%s') AS fetchedAt
        FROM ranked_chunks WHERE chunk_rank <= 2 ORDER BY slug, chunk_index"""
    with connection() as conn, conn.cursor() as cursor:
        cursor.execute(query, slugs)
        return list(cursor.fetchall())


def imported_references(topic, scope):
    scopes = ["national"] + (["seoul", "sejong"] if scope == "both" else [scope])
    words = topic if isinstance(topic,list) else [topic]
    patterns = ["%" + w + "%" for w in words[:6]]
    if not patterns:
        return []
    condition = " OR ".join(["REPLACE(CONCAT_WS(' ',name,summary,facts),' ','') LIKE %s"]*len(patterns))
    with connection() as conn, conn.cursor() as cursor:
        cursor.execute(f"""SELECT name, provider, official_url AS url, CAST(checked_at AS CHAR) AS checked,
                   external_id AS code, facts, summary, scopes,
                   source_code AS source, period_text AS period, source_modified AS modified
            FROM imported_benefits b
            WHERE withdrawn=FALSE AND (closes_on IS NULL OR closes_on >= CURRENT_DATE)
              AND JSON_OVERLAPS(scopes, %s) AND ({condition})
              AND NOT EXISTS (SELECT 1 FROM benefit_programs p
                              WHERE p.official_url=b.official_url OR p.name=b.name)
            ORDER BY (JSON_CONTAINS(scopes, '"national"') = 0) DESC, (name LIKE %s) DESC, (CONCAT(name, summary) REGEXP '대학생|대학원생|청년|학자금|장학금') DESC,
                     (source_code='gov24') DESC, checked_at DESC, source_code, external_id LIMIT 80""",
                       (json.dumps(scopes), *patterns, patterns[0]))
        return cursor.fetchall()


def read_documents(urls):
    """Load only the current versions of the cited public documents."""
    from hashlib import sha256
    if not urls or not get_settings().database_url:
        return []
    hashes=[sha256(u.encode()).hexdigest() for u in urls[:8]]
    try:
        with connection() as db,db.cursor() as cur:
            cur.execute("""SELECT p.owner_url,p.url,p.name,p.status,p.reason,p.passages
                FROM source_passages p LEFT JOIN scholarship_notices n ON p.owner_url=n.url
                WHERE p.owner_hash IN ("""+",".join(["%s"]*len(hashes))+""")
                  AND (n.id IS NULL OR p.version_hash=COALESCE(n.version_hash,n.digest))
                ORDER BY p.owner_hash,p.format='html' DESC,p.source_id LIMIT 48""",hashes)
            rows=list(cur.fetchall())
            for row in rows:
                row["passages"]=json.loads(row["passages"])
            cur.execute("""SELECT official_url, name, facts FROM imported_benefits WHERE withdrawn=0
                AND official_url IN ("""+",".join(["%s"]*len(hashes))+") AND facts IS NOT NULL",urls[:8])
            for row in cur.fetchall():
                fields=json.loads(row["facts"])
                rows.append(dict(owner_url=row["official_url"],url=row["official_url"],name=row["name"],
                    status="read",reason="",passages=[dict(location=k,text=v,method="api")
                    for k,v in fields.items() if isinstance(v,str) and v]))
            return rows
    except pymysql.err.ProgrammingError as exc:
        if exc.args[0]!=1146:
            raise
        return []


def indexed_owners(ids):
    if not ids:
        return []
    with connection() as db,db.cursor() as cur:
        cur.execute("""SELECT owner_url AS url,name,DATE_FORMAT(checked_at,'%%Y-%%m-%%d') AS checked
                      FROM source_passages WHERE owner_hash IN ("""+",".join(["%s"]*len(ids))+""")
                      AND format='html' AND status='read' LIMIT 8""",ids)
        return list(cur.fetchall())
