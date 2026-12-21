"""Rebuild sql/LIBRARY.md, the SQL library's table of contents (story 8.2).

The app rebuilds the index on every save and delete. Run this after
editing or adding a file in sql/library/ by hand.

    python scripts/library_index.py           # rebuild
    python scripts/library_index.py --check   # exit 1 if the index is out of date
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import library  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="report only; exit 1 if out of date")
    args = parser.parse_args()
    if args.check:
        ok = library.index_is_current()
        print("sql/LIBRARY.md is up to date." if ok else
              "sql/LIBRARY.md is out of date. Run: python scripts/library_index.py")
        return 0 if ok else 1
    path = library.write_index()
    entries = library.entries()
    print(f"Wrote {path.relative_to(ROOT)}: {len(entries)} scripts.")
    for e in entries:
        if library.status(e):
            print(f"  {e.title}: {library.status(e)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
