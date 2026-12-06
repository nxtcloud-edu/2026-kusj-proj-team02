import os
from pathlib import Path

from .repositories.postgres import connection


def _database_root() -> Path:
    configured = Path(os.getenv("DATABASE_ROOT", "database"))
    if configured.exists():
        return configured
    return Path(__file__).resolve().parents[4] / "database"


def bootstrap_database() -> None:
    root = _database_root()
    sql_files = [
        *sorted((root / "migrations").glob("*.sql")),
        *sorted((root / "seeds").glob("*.sql")),
    ]
    if not sql_files:
        raise RuntimeError(f"database SQL files not found under {root}")

    with connection() as conn:
        for path in sql_files:
            conn.execute(path.read_text(encoding="utf-8"))
        conn.commit()


if __name__ == "__main__":
    bootstrap_database()
