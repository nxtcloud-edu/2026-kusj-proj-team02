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


def semantic_search(vector: list[float], limit: int = 6) -> list[dict]:
    with connection() as conn:
        rows = conn.execute(
            """SELECT bp.slug AS "benefitSlug", sd.title, sd.source_url AS "sourceUrl",
                      left(dc.content, 650) AS excerpt, 1 - (dc.embedding <=> %s::vector) AS score
               FROM document_chunks dc
               JOIN source_documents sd ON sd.id = dc.document_id
               JOIN benefit_programs bp ON bp.id = sd.benefit_id
               WHERE dc.embedding IS NOT NULL
               ORDER BY dc.embedding <=> %s::vector
               LIMIT %s""",
            (json.dumps(vector), json.dumps(vector), limit),
        ).fetchall()
        return [dict(row) for row in rows]
