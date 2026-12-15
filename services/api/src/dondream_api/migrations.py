"""Apply versioned MySQL migrations, then explicitly refresh reviewed seed data."""
import hashlib
import os
from pathlib import Path
from .repositories.mysql import connection, read_catalog


def _database_root() -> Path:
    configured = Path(os.getenv("DATABASE_ROOT", "database"))
    return configured if configured.exists() else Path(__file__).resolve().parents[4] / "database"


# MySQL commits each DDL statement on its own, so a multi-statement file can fail
# half-applied. 001 predates this rule and is rerun-safe via IF NOT EXISTS.
MULTI_STATEMENT_BASELINE = {"001_init.sql"}


def statements(name: str, sql: str) -> list[str]:
    # Splits on ';', so comments and literals must not contain ';' (see DEVELOPMENT.md).
    parts = [s for s in sql.split(';') if s.strip() and not all(
        line.strip().startswith('--') or not line.strip() for line in s.splitlines())]
    if len(parts) != 1 and name not in MULTI_STATEMENT_BASELINE:
        raise RuntimeError(f"{name}: a migration must contain exactly one statement, found {len(parts)}")
    return parts


def bootstrap_database() -> None:
    root = _database_root()
    if not (root / "migrations" / "001_init.sql").exists():
        raise RuntimeError(f"database SQL files not found under {root}")
    files = sorted((root / "migrations").glob("*.sql"))
    planned = {path.name: statements(path.name, path.read_text(encoding="utf-8")) for path in files}
    with connection() as conn, conn.cursor() as cursor:
        cursor.execute("SELECT GET_LOCK('dondream_migration', 10) AS acquired")
        if cursor.fetchone()['acquired'] != 1:
            raise RuntimeError("another migration is running")
        cursor.execute("""CREATE TABLE IF NOT EXISTS schema_migrations (
            name VARCHAR(160) PRIMARY KEY, checksum CHAR(64) NOT NULL)""")
        for path in files:
            sql = path.read_text(encoding="utf-8")
            checksum = hashlib.sha256(sql.encode()).hexdigest()
            cursor.execute("SELECT checksum FROM schema_migrations WHERE name=%s", (path.name,))
            row = cursor.fetchone()
            if row:
                if row['checksum'] != checksum:
                    raise RuntimeError(f"applied migration changed: {path.name}")
                continue
            for statement in planned[path.name]:
                if path.name == '002_benefit_contract.sql':
                    cursor.execute("""SELECT 1 FROM information_schema.table_constraints
                        WHERE constraint_schema=DATABASE() AND table_name='benefit_programs'
                        AND constraint_name='benefit_contract'""")
                    if cursor.fetchone():
                        continue  # Recover a crash after MySQL's implicit DDL commit.
                if path.name == '004_benefit_regions.sql':
                    cursor.execute("""SELECT
                        EXISTS(SELECT 1 FROM information_schema.columns
                          WHERE table_schema=DATABASE() AND table_name='benefit_programs' AND column_name='regions') AS has_column,
                        EXISTS(SELECT 1 FROM information_schema.table_constraints
                          WHERE constraint_schema=DATABASE() AND table_name='benefit_programs'
                            AND constraint_name='benefit_regions_contract') AS has_constraint""")
                    region_schema = cursor.fetchone()
                    if region_schema['has_column'] and region_schema['has_constraint']:
                        continue  # Recover an atomic ALTER after a crash before migration history was recorded.
                    if region_schema['has_column'] or region_schema['has_constraint']:
                        raise RuntimeError('benefit region migration is only partially applied')
                if path.name == '005_benefit_guide.sql':
                    cursor.execute("SHOW COLUMNS FROM benefit_programs LIKE 'guide'")
                    if cursor.fetchone():
                        continue
                cursor.execute(statement)
            cursor.execute("INSERT INTO schema_migrations VALUES (%s,%s)", (path.name, checksum))
            conn.commit()
        for path in sorted((root / "seeds").glob("*.sql")):
            cursor.execute(path.read_text(encoding="utf-8"))
        read_catalog(cursor)  # Reject invalid date/range seed data before DML commit.
        conn.commit()
        cursor.execute("SELECT RELEASE_LOCK('dondream_migration')")


if __name__ == "__main__":
    bootstrap_database()
