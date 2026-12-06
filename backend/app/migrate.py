from pathlib import Path
from .db import connection


def migrate() -> None:
    root = Path(__file__).resolve().parent.parent / "database"
    with connection() as conn:
        for path in sorted(root.glob("*.sql")):
            conn.execute(path.read_text(encoding="utf-8"))
        conn.commit()


if __name__ == "__main__":
    migrate()
