"""Tests for the analyst drills (Epic 5)."""

import sqlite3
import subprocess
import sys
from pathlib import Path

import drill_db

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "etl"))
import reset_db  # noqa: E402
import snapshot  # noqa: E402


def test_reset_restores_the_clean_copy_exactly(tmp_path):
    db = drill_db.build(tmp_path)
    clean = snapshot.fingerprint(snapshot.clean_path(db))
    with sqlite3.connect(db) as conn:
        conn.execute("DELETE FROM patient WHERE patient_id = 'p1'")
    assert snapshot.fingerprint(db) != clean
    clean_fp, before, after, _ = reset_db.reset(db)
    assert before != clean_fp and after == clean_fp == clean


def test_reset_script_runs_from_the_command_line(tmp_path):
    db = drill_db.build(tmp_path)
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "reset_db.py"), "--db", str(db)],
                         capture_output=True, text=True, check=True).stdout
    assert "After reset" in out and "matches clean copy" in out
