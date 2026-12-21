"""Tests for the query runner (story 2.2).

Each test builds a tiny database of its own, so the tests don't need
Synthea data and can't damage data/census.db.

Run from the repo root:  python -m pytest
"""

import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import query_runner as qr  # noqa: E402


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "test.db"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE patient (patient_id TEXT, name TEXT, sex TEXT)")
    conn.executemany("INSERT INTO patient VALUES (?, ?, ?)",
                     [(str(i), f"Patient {i}", "female" if i % 2 else "male")
                      for i in range(1500)])
    conn.commit()
    conn.close()
    return path


@pytest.fixture
def sql_dir(tmp_path, monkeypatch):
    folder = tmp_path / "sql"
    folder.mkdir()
    monkeypatch.setattr(qr, "SQL_DIR", folder)
    return folder


def patient_count(path):
    with sqlite3.connect(path) as conn:
        return conn.execute("SELECT count(*) FROM patient").fetchone()[0]


# ------------------------------------------------------- 2.2 named queries

def test_named_query_runs_with_params_and_is_logged(db, sql_dir):
    (sql_dir / "by_sex.sql").write_text(
        "-- Test query\nSELECT name FROM patient WHERE sex = :sex")
    log = qr.QueryLog()
    result = qr.run_named(db, "by_sex", log, {"sex": "female"})

    assert len(result.rows) == 750
    assert log.entries == [result]
    entry = log.entries[0]
    assert entry.name == "by_sex"
    assert "WHERE sex = :sex" in entry.sql
    assert entry.params == {"sex": "female"}
    assert entry.ms >= 0 and entry.ran_at


def test_named_query_is_not_capped(db, sql_dir):
    (sql_dir / "all.sql").write_text("SELECT * FROM patient")
    assert len(qr.run_named(db, "all", qr.QueryLog()).rows) == 1500


def test_stub_file_is_reported_not_run(db, sql_dir):
    (sql_dir / "stub.sql").write_text("-- F1 census\n-- Expected columns: name, age\n")
    log = qr.QueryLog()
    with pytest.raises(qr.StubQuery):
        qr.run_named(db, "stub", log)
    assert log.entries == []
