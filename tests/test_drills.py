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


# ------------------------------------------------- 5.4 high_crit_allergies

def allergy_counts(db):
    """patient_id -> (deceased, high allergies, all allergies), counted in Python."""
    with closing(sqlite3.connect(db)) as conn:
        out = {pid: [dead, 0, 0] for pid, dead in conn.execute("SELECT patient_id, deceased FROM patient")}
        for pid, crit in conn.execute("SELECT patient_id, criticality FROM allergy"):
            out[pid][1] += crit == "high"
            out[pid][2] += 1
    return out


@pytest.mark.parametrize("seed", range(5))
def test_high_crit_allergies_builds_every_test_case(tmp_path, seed):
    db = drill_db.build(tmp_path)
    before = allergy_counts(db)
    drills.inject(db, "high_crit_allergies", seed=seed)
    after = allergy_counts(db)
    [key] = drills.reveal(db)
    d = key["details"]

    # Positive cases: living, 2+ high allergies, newly so. At least 3, plus the mixed one.
    positives = d["should_appear"]
    assert len(positives) >= 4
    for pid, high in positives.items():
        dead, h, _ = after[pid]
        assert dead == 0 and h >= 2 and h == high and before[pid][1] == 0

    # Boundary case: living, exactly 1 high allergy.
    boundary = d["should_not_appear"]["boundary_exactly_one_high"]
    assert after[boundary][0] == 0 and after[boundary][1] == 1
    assert after[boundary][2] >= 2          # has a low one too, so counting all allergies would be wrong

    # Negative case: deceased, 2+ high allergies.
    deceased = d["should_not_appear"]["negative_deceased_with_high"]
    assert after[deceased][0] == 1 and after[deceased][1] >= 2

    # Mixed case: 2 high plus at least 1 low; the right count is 2, not the total.
    mixed = d["trap_mixed_high_and_low"]
    assert positives[mixed["patient_id"]] == 2 == mixed["high"]
    assert mixed["all_allergies"] >= 3 and after[mixed["patient_id"]][2] == mixed["all_allergies"]

    # Nobody else qualifies: exactly the positives are living with 2+ high.
    qualifying = {pid for pid, (dead, h, _) in after.items() if not dead and h >= 2}
    assert qualifying == set(positives)


def test_high_crit_allergies_only_adds_marked_rows_and_reset_removes_them(tmp_path):
    db = drill_db.build(tmp_path)
    clean = snapshot.fingerprint(db)
    with closing(sqlite3.connect(db)) as conn:
        original = conn.execute("SELECT * FROM allergy ORDER BY allergy_id").fetchall()
    drills.inject(db, "high_crit_allergies", seed=7)
    with closing(sqlite3.connect(db)) as conn:
        rows = conn.execute("SELECT * FROM allergy ORDER BY allergy_id").fetchall()
        injected = [r for r in rows if r[0].startswith("injected-")]
    assert [r for r in rows if not r[0].startswith("injected-")] == original   # nothing existing changed
    assert len(injected) == drills.reveal(db)[0]["details"]["injected_rows"] >= 11

    reset_db.reset(db)
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute("SELECT count(*) FROM allergy WHERE allergy_id LIKE 'injected-%'").fetchone()[0] == 0
        assert conn.execute("SELECT * FROM allergy ORDER BY allergy_id").fetchall() == original
    assert snapshot.fingerprint(db) == clean


def test_random_never_picks_practice_data():
    assert drills.NOT_RANDOM <= set(drills.SCENARIOS)
    src = (ROOT / "scripts" / "inject_scenario.py").read_text(encoding="utf-8")
    assert "sorted(set(SCENARIOS) - NOT_RANDOM)" in src
