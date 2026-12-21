"""Story 5.2: the clean copy of the reporting database, and fingerprints.

After every successful ETL run, load.py saves data/census.clean.db. The
drill scripts change census.db; reset_db.py copies the clean one back.

Copies use SQLite's backup API, not a plain file copy, so they are safe
even while the app has the database open (Windows locks open files).
"""

import hashlib
import sqlite3
from pathlib import Path


def clean_path(db_path):
    """data/census.db -> data/census.clean.db"""
    db_path = Path(db_path)
    return db_path.with_name(db_path.stem + ".clean" + db_path.suffix)


def copy_db(source, target):
    src = sqlite3.connect(source)
    dst = sqlite3.connect(target)
    try:
        src.backup(dst)
    finally:
        src.close()
        dst.close()


def fingerprint(db_path):
    """A short hash of every table's contents. Same data, same fingerprint."""
    conn = sqlite3.connect(db_path)
    try:
        digest = hashlib.sha256()
        for line in conn.iterdump():
            digest.update(line.encode("utf-8"))
        return digest.hexdigest()[:16]
    finally:
        conn.close()


def save_clean_copy(db_path):
    target = clean_path(db_path)
    copy_db(db_path, target)
    return target
