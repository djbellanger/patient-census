"""Tests for the analyst drills (Epic 5)."""

import sqlite3
from contextlib import closing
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
    with closing(sqlite3.connect(db)) as conn:
        conn.execute("DELETE FROM patient WHERE patient_id = 'p1'")
        conn.commit()
    assert snapshot.fingerprint(db) != clean
    clean_fp, before, after, _ = reset_db.reset(db)
    assert before != clean_fp and after == clean_fp == clean


def test_reset_script_runs_from_the_command_line(tmp_path):
    db = drill_db.build(tmp_path)
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "reset_db.py"), "--db", str(db)],
                         capture_output=True, text=True, check=True).stdout
    assert "After reset" in out and "matches clean copy" in out


# ------------------------------------------------------------ 5.1 scenarios

import json  # noqa: E402

import pytest  # noqa: E402

import inject_scenario as drills  # noqa: E402


@pytest.mark.parametrize("name", sorted(drills.SCENARIOS))
def test_each_scenario_changes_data_logs_quietly_and_resets(tmp_path, name):
    db = drill_db.build(tmp_path)
    clean = snapshot.fingerprint(db)

    drill_id = drills.inject(db, name)

    assert snapshot.fingerprint(db) != clean            # it changed something
    with closing(sqlite3.connect(db)) as conn:
        log = conn.execute("SELECT * FROM drill_log").fetchall()
    assert [row[0] for row in log] == [drill_id]        # drill is logged as active
    logged_text = " ".join(str(v) for row in log for v in row)
    for scenario in drills.SCENARIOS:                   # ...but never says which
        assert scenario not in logged_text
        assert scenario.replace("_", " ") not in logged_text

    [key] = drills.reveal(db)                           # answer key exists, outside the DB
    assert key["scenario"] == name and key["details"]

    clean_fp, _, after, archived = reset_db.reset(db)   # and reset undoes it
    assert after == clean_fp == clean and archived == 1
    assert drills.reveal(db) == []                      # no active drills left
    assert drills.reveal(db, drill_id)[0]["scenario"] == name   # still revealable


def test_targets_vary_between_runs(tmp_path):
    db = drill_db.build(tmp_path)
    targets = set()
    for seed in range(12):
        drills.inject(db, "duplicate_patient", seed=seed)
        targets.add(drills.reveal(db)[-1]["details"]["original_patient_id"])
        reset_db.reset(db)
    assert len(targets) > 1


def test_drill_needs_a_clean_copy(tmp_path):
    db = drill_db.build(tmp_path)
    snapshot.clean_path(db).unlink()
    with pytest.raises(SystemExit):
        drills.inject(db, "missed_dose")


def test_answer_keys_are_gitignored():
    out = subprocess.run(["git", "check-ignore", "data/drills/abc123.json",
                          "data/census.clean.db"], cwd=ROOT, capture_output=True, text=True)
    assert out.stdout.split() == ["data/drills/abc123.json", "data/census.clean.db"]


def test_scenarios_doc_matches_the_script():
    doc = (ROOT / "docs" / "SCENARIOS.md").read_text(encoding="utf-8")
    for name, (_, symptom) in drills.SCENARIOS.items():
        assert f"| `{name}` | {symptom} |" in doc


def test_drill_log_exists_and_is_empty_after_load_and_reset(tmp_path):
    db = drill_db.build(tmp_path)
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute("SELECT count(*) FROM drill_log").fetchone()[0] == 0
    drills.inject(db, "changed_threshold")
    reset_db.reset(db)
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute("SELECT count(*) FROM drill_log").fetchone()[0] == 0
