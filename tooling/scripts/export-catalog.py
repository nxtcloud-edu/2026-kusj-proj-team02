"""Export the reviewed active DB rules into the offline web snapshot."""
import argparse
import json
from pathlib import Path

from dondream_api.repositories.postgres import list_active_benefits

SNAPSHOT = Path(__file__).resolve().parents[2] / "apps/web/src/domain/benefits/catalog.json"


def snapshot(rows):
    return sorted(rows, key=lambda row: row["id"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rows = snapshot(list_active_benefits())
    if args.check:
        if snapshot(json.loads(SNAPSHOT.read_text())) != rows:
            raise SystemExit("DB and offline snapshot differ")
    else:
        SNAPSHOT.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
