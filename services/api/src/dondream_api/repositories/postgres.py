import json
from contextlib import contextmanager
import boto3
import psycopg
from psycopg.rows import dict_row
from ..core.config import get_settings


def _database_url() -> str:
    settings = get_settings()
    if settings.database_url:
        return settings.database_url
    if not settings.database_secret_arn:
        raise RuntimeError("DATABASE_URL or DATABASE_SECRET_ARN is required")
    secret = boto3.client("secretsmanager", region_name=settings.aws_region).get_secret_value(SecretId=settings.database_secret_arn)
    data = json.loads(secret["SecretString"])
    return f"postgresql://{data['username']}:{data['password']}@{data['host']}:{data['port']}/{data.get('dbname', 'campusfit')}"


@contextmanager
def connection():
    with psycopg.connect(_database_url(), row_factory=dict_row, connect_timeout=5) as conn:
        yield conn


def list_active_benefits() -> list[dict]:
    with connection() as conn:
        rows = conn.execute(
            """SELECT slug AS id, name, provider, category, summary, benefit_text AS benefit,
                      application_period AS period, verified_at::text AS "verifiedAt",
                      official_url AS "officialUrl", apply_url AS "applyUrl", documents,
                      eligibility_rules AS rules, manual_checks AS "manualChecks", source_note AS "sourceNote"
               FROM benefit_programs WHERE is_active = TRUE ORDER BY name"""
        ).fetchall()
        return [dict(row) for row in rows]


def save_profile(user_sub: str, profile: dict) -> None:
    with connection() as conn:
        conn.execute(
            """INSERT INTO user_profiles (user_sub, profile) VALUES (%s, %s)
               ON CONFLICT (user_sub) DO UPDATE SET profile = EXCLUDED.profile, updated_at = now()""",
            (user_sub, json.dumps(profile)),
        )
        conn.commit()


def semantic_search(vector: list[float]) -> list[dict]:
    settings = get_settings()
    with connection() as conn:
        return conn.execute(
            """WITH latest AS (
                 SELECT DISTINCT ON (bp.id) bp.slug, sd.id, sd.title, sd.source_url, sd.fetched_at
                 FROM benefit_programs bp JOIN source_documents sd ON sd.benefit_id = bp.id
                 WHERE bp.is_active AND sd.source_url = bp.official_url AND sd.http_status BETWEEN 200 AND 299
                 ORDER BY bp.id, sd.fetched_at DESC, sd.id
               ), scored AS (
                 SELECT latest.*, dc.id AS chunk_id, left(dc.content, 650) AS excerpt,
                        1 - (dc.embedding <=> %s::vector) AS score
                 FROM latest JOIN document_chunks dc ON dc.document_id = latest.id
                 WHERE dc.embedding IS NOT NULL AND btrim(dc.content) <> ''
               ), unique_hits AS (
                 SELECT DISTINCT ON (slug, excerpt) * FROM scored
                 WHERE score BETWEEN %s AND 1.000001
                 ORDER BY slug, excerpt, score DESC, chunk_id
               ), ranked AS (
                 SELECT *, row_number() OVER (PARTITION BY slug ORDER BY score DESC, chunk_id) AS position
                 FROM unique_hits
               )
               SELECT slug AS "benefitSlug", title, source_url AS "sourceUrl", excerpt,
                      chunk_id::text AS "chunkId", fetched_at AS "fetchedAt", least(score, 1) AS score
               FROM ranked WHERE position <= 2 ORDER BY score DESC, slug, chunk_id LIMIT %s""",
            (json.dumps(vector), settings.similarity_threshold, settings.search_top_k),
        ).fetchall()
