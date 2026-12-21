"""Tests for the query runner (stories 2.2 and 2.4).

Each test builds a tiny database of its own, so the tests don't need
Synthea data and can't damage data/census.db.

Run from the repo root:  python -m pytest
"""

import sqlite3
from contextlib import closing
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
    with closing(sqlite3.connect(path)) as conn:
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


def test_log_is_newest_first(db, sql_dir):
    log = qr.QueryLog()
    qr.run_console(db, "SELECT 1", log)
    qr.run_console(db, "SELECT 2", log)
    assert [e.sql for e in log.entries] == ["SELECT 2", "SELECT 1"]


# ---------------------------------------------------- 2.4 console guardrails

@pytest.mark.parametrize("sql", [
    "SELECT * FROM patient LIMIT 5",
    "select * from patient limit 5",
    "-- a comment first\nSELECT * FROM patient LIMIT 5",
    "/* block comment */ SELECT * FROM patient LIMIT 5",
    "WITH f AS (SELECT * FROM patient WHERE sex = 'female') SELECT * FROM f LIMIT 5",
])
def test_reads_are_allowed(db, sql):
    assert len(qr.run_console(db, sql, qr.QueryLog()).rows) == 5


@pytest.mark.parametrize("sql, message", [
    ("DELETE FROM patient", "starts with DELETE"),
    ("UPDATE patient SET name = 'x'", "starts with UPDATE"),
    ("DROP TABLE patient", "starts with DROP"),
    ("PRAGMA table_info(patient)", "starts with PRAGMA"),
    ("ATTACH 'other.db' AS other", "starts with ATTACH"),
    # Passes the keyword check, stopped by the read-only filter:
    ("WITH x AS (SELECT 1) DELETE FROM patient", "DELETE rows"),
    ("WITH x AS (SELECT 1) UPDATE patient SET name = 'x'", "UPDATE rows"),
    ("WITH x AS (SELECT 1) INSERT INTO patient SELECT * FROM patient", "INSERT rows"),
    # A second statement smuggled in after a SELECT:
    ("SELECT 1; DROP TABLE patient", "one statement at a time"),
    ("", "Type a query first"),
])
def test_writes_are_refused_with_a_clear_message(db, sql, message):
    log = qr.QueryLog()
    with pytest.raises(qr.RefusedQuery, match=message):
        qr.run_console(db, sql, log)
    assert patient_count(db) == 1500   # nothing changed
    assert log.entries == []           # refused queries never ran, so aren't logged


def test_console_caps_at_1000_rows(db):
    result = qr.run_console(db, "SELECT * FROM patient", qr.QueryLog())
    assert len(result.rows) == 1000
    assert result.truncated


def test_console_not_flagged_when_under_cap(db):
    assert not qr.run_console(db, "SELECT * FROM patient LIMIT 999", qr.QueryLog()).truncated


def test_sql_mistakes_surface_as_sqlite_errors_and_are_logged(db):
    log = qr.QueryLog()
    with pytest.raises(sqlite3.OperationalError, match="no such table"):
        qr.run_console(db, "SELECT * FROM nope", log)
    [entry] = log.entries
    assert "no such table" in entry.error and entry.sql == "SELECT * FROM nope"


def test_failed_named_query_is_logged_with_its_error(db, sql_dir):
    (sql_dir / "broken.sql").write_text("SELECT missing_column FROM patient")
    log = qr.QueryLog()
    with pytest.raises(sqlite3.OperationalError):
        qr.run_named(db, "broken", log, {"as_of": "x"})
    [entry] = log.entries
    assert entry.name == "broken"
    assert "no such column: missing_column" in entry.error
    assert entry.params == {"as_of": "x"}


def test_missing_parameter_is_logged_as_a_failure(db, sql_dir):
    (sql_dir / "needs_param.sql").write_text("SELECT * FROM patient WHERE sex = :sex")
    log = qr.QueryLog()
    with pytest.raises(sqlite3.ProgrammingError):
        qr.run_named(db, "needs_param", log, {})
    assert log.entries[0].error


def test_missing_database_explains_how_to_build_it(tmp_path):
    with pytest.raises(FileNotFoundError, match="Run the ETL first"):
        qr.run_console(tmp_path / "missing.db", "SELECT 1", qr.QueryLog())


def test_database_in_a_folder_with_spaces_and_accents(tmp_path, db):
    # Windows user folders can look like "C:/Users/Jose Garcia/..."; the
    # read-only address must still find the file.
    folder = tmp_path / "My Folder Jos\u00e9"
    folder.mkdir()
    target = folder / "census db.db"
    target.write_bytes(db.read_bytes())
    assert len(qr.run_console(target, "SELECT * FROM patient LIMIT 3", qr.QueryLog()).rows) == 3
