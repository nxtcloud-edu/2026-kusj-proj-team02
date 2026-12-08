"""Apply versioned MySQL migrations, then explicitly refresh reviewed seed data."""
import hashlib
import os
from pathlib import Path
from .repositories.mysql import connection, read_catalog


def _database_root() -> Path:
    configured = Path(os.getenv("DATABASE_ROOT", "database"))
    return configured if configured.exists() else Path(__file__).resolve().parents[4] / "database"


def bootstrap_database() -> None:
    root = _database_root()
    if not (root / "migrations" / "001_init.sql").exists():
        raise RuntimeError(f"database SQL files not found under {root}")
    with connection() as conn, conn.cursor() as cursor:
        cursor.execute("SELECT GET_LOCK('dondream_migration', 10) AS acquired")
        if cursor.fetchone()['acquired'] != 1:
            raise RuntimeError("another migration is running")
        cursor.execute("""CREATE TABLE IF NOT EXISTS schema_migrations (
            name VARCHAR(160) PRIMARY KEY, checksum CHAR(64) NOT NULL)""")
        for path in sorted((root / "migrations").glob("*.sql")):
            sql = path.read_text(encoding="utf-8")
            checksum = hashlib.sha256(sql.encode()).hexdigest()
            cursor.execute("SELECT checksum FROM schema_migrations WHERE name=%s", (path.name,))
            row = cursor.fetchone()
            if row:
                if row['checksum'] != checksum:
                    raise RuntimeError(f"applied migration changed: {path.name}")
                continue
            # Project SQL has no procedures or semicolons in literals.
            for statement in sql.split(';'):
                if statement.strip():
                    if path.name == '002_benefit_contract.sql':
                        cursor.execute("""SELECT 1 FROM information_schema.table_constraints
                            WHERE constraint_schema=DATABASE() AND table_name='benefit_programs'
                            AND constraint_name='benefit_contract'""")
                        if cursor.fetchone():
                            continue  # Recover a crash after MySQL's implicit DDL commit.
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
