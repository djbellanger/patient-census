"""Story 5.2: restore the clean database from the last ETL run.

Ends any active drill: every change a scenario made is undone, and the
drill's answer key is moved to data/drills/history/ so --reveal still
works for it afterward.

Usage:
    python scripts/reset_db.py [--db data/census.db]
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "etl"))
import snapshot  # noqa: E402


def archive_answer_keys(db_path):
    drills = Path(db_path).parent / "drills"
    history = drills / "history"
    moved = 0
    for key in drills.glob("*.json"):
        history.mkdir(parents=True, exist_ok=True)
        key.replace(history / key.name)
        moved += 1
    return moved


def reset(db_path):
    clean = snapshot.clean_path(db_path)
    if not clean.exists():
        sys.exit(f"No clean copy at {clean}. Run the ETL first: "
                 "python etl/load.py --input synthea/output/fhir --db data/census.db")
    clean_fp = snapshot.fingerprint(clean)
    before = snapshot.fingerprint(db_path) if Path(db_path).exists() else "(missing)"
    snapshot.copy_db(clean, db_path)
    after = snapshot.fingerprint(db_path)
    archived = archive_answer_keys(db_path)
    return clean_fp, before, after, archived


def main():
    parser = argparse.ArgumentParser(description="Restore the clean database.")
    parser.add_argument("--db", default=str(ROOT / "data" / "census.db"))
    args = parser.parse_args()

    clean_fp, before, after, archived = reset(args.db)
    yes_no = lambda fp: "matches clean copy" if fp == clean_fp else "DIFFERS from clean copy"
    print(f"Clean copy:    {clean_fp}")
    print(f"Before reset:  {before}  ({yes_no(before)})")
    print(f"After reset:   {after}  ({yes_no(after)})")
    if archived:
        print(f"Ended {archived} drill(s). Answer keys kept in data/drills/history/.")
    if after != clean_fp:
        sys.exit("Reset failed: the database does not match the clean copy.")


if __name__ == "__main__":
    main()
