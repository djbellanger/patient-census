"""Story 5.1: apply a named, reversible data problem to census.db.

A drill is practice for a real analyst ticket: something in the data is
wrong, and you find it with your own SQL in the console.

- Every scenario picks a random target each run. The code shows how a
  problem is made, never which rows were hit, so reading it doesn't give
  the answer away.
- Each run adds a row to drill_log saying a drill is active and when. It
  never says what changed.
- The answer key goes to data/drills/ (gitignored, never in the repo).
  Read it with --reveal once you've written up your finding.
- scripts/reset_db.py undoes every scenario by restoring the clean copy.

Usage:
    python scripts/inject_scenario.py --list
    python scripts/inject_scenario.py duplicate_patient
    python scripts/inject_scenario.py --random      # scenario kept secret
    python scripts/inject_scenario.py --reveal      # answer keys of active drills
    python scripts/inject_scenario.py --reveal ID   # one drill, active or ended
"""

import argparse
import json
import random
import secrets
import sqlite3
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "etl"))
import snapshot  # noqa: E402

VITALS = ("8867-4", "8480-6", "8310-5", "59408-5", "9279-1")


class NoTarget(Exception):
    """The database has nothing this scenario can safely change."""


def as_of(conn):
    return datetime.fromisoformat(conn.execute("SELECT as_of FROM simulation_setting").fetchone()[0])


def living_adults(conn):
    cutoff = (as_of(conn) - timedelta(days=round(18 * 365.25))).date().isoformat()
    return [r[0] for r in conn.execute(
        "SELECT patient_id FROM patient WHERE deceased = 0 AND birth_date <= ? "
        "ORDER BY patient_id", (cutoff,))]


# ---------------------------------------------------------------- scenarios
# Each takes (conn, rng) and returns the answer key details as a dict.

def duplicate_patient(conn, rng):
    """A second registration for an existing patient: same name, birth date,
    and sex, but a new patient_id and none of the original's chart."""
    candidates = living_adults(conn)
    if not candidates:
        raise NoTarget("no living adult patients")
    original = rng.choice(candidates)
    row = conn.execute("SELECT name, birth_date, sex FROM patient WHERE patient_id = ?",
                       (original,)).fetchone()
    duplicate = str(uuid.UUID(int=rng.getrandbits(128)))
    conn.execute("INSERT INTO patient VALUES (?, ?, ?, ?, 0, NULL)", (duplicate, *row))
    return {"original_patient_id": original, "duplicate_patient_id": duplicate,
            "name": row[0], "birth_date": row[1]}


def missed_dose(conn, rng):
    """The latest charted dose of an on-schedule order disappears, so the
    order becomes overdue."""
    now = as_of(conn)
    candidates = []
    for request_id, freq in conn.execute(
            "SELECT DISTINCT a.request_id, r.frequency_hours FROM medication_admin a "
            "JOIN medication_request r ON r.request_id = a.request_id "
            "WHERE a.source = 'simulated' ORDER BY a.request_id"):
        admin_id, scheduled = conn.execute(
            "SELECT admin_id, scheduled_at FROM medication_admin WHERE request_id = ? "
            "ORDER BY scheduled_at DESC LIMIT 1", (request_id,)).fetchone()
        scheduled = datetime.fromisoformat(scheduled)
        on_track = scheduled + timedelta(hours=freq) > now
        overdue_once_removed = scheduled <= now - timedelta(hours=2)
        if on_track and overdue_once_removed:
            candidates.append((request_id, admin_id))
    if not candidates:
        raise NoTarget("no on-schedule orders with a dose at least 2 hours old")
    request_id, admin_id = rng.choice(candidates)
    removed = conn.execute("SELECT * FROM medication_admin WHERE admin_id = ?",
                           (admin_id,)).fetchone()
    conn.execute("DELETE FROM medication_admin WHERE admin_id = ?", (admin_id,))
    return {"request_id": request_id, "removed_admin_id": admin_id,
            "removed_row": list(removed)}


def bad_timestamp(conn, rng):
    """An older vital sign reading gets a typo in its year, which makes it
    the patient's 'latest' reading."""
    adults = set(living_adults(conn))
    limits = {code: (low, high) for code, low, high in
              conn.execute("SELECT loinc_code, low, high FROM vital_threshold")}
    found, abnormal = [], []
    for obs_id, patient_id, code, value, effective in conn.execute(
            f"SELECT obs_id, patient_id, loinc_code, value, effective_at FROM observation "
            f"WHERE loinc_code IN ({','.join('?' * len(VITALS))}) AND value IS NOT NULL "
            f"ORDER BY obs_id", VITALS):
        if patient_id not in adults:
            continue
        latest = conn.execute(
            "SELECT max(effective_at) FROM observation WHERE patient_id = ? AND loinc_code = ?",
            (patient_id, code)).fetchone()[0]
        if effective == latest:
            continue
        found.append((obs_id, effective, latest))
        low, high = limits.get(code, (None, None))
        if (low is not None and value < low) or (high is not None and value > high):
            abnormal.append((obs_id, effective, latest))
    pool = abnormal or found   # prefer a reading the vitals worklist would show
    if not pool:
        raise NoTarget("no older vital sign readings for living adults")
    obs_id, old, latest = rng.choice(pool)
    new = str(int(latest[:4]) + 1) + old[4:]    # e.g. 2026 typed as 2027
    conn.execute("UPDATE observation SET effective_at = ? WHERE obs_id = ?", (new, obs_id))
    return {"obs_id": obs_id, "old_effective_at": old, "new_effective_at": new}


def changed_threshold(conn, rng):
    """A threshold is edited with a factor-of-ten typo. The ETL never
    overwrites edited thresholds, so a reload would not fix it."""
    choices = []
    for code, display, low, high in conn.execute(
            "SELECT loinc_code, display, low, high FROM vital_threshold ORDER BY loinc_code"):
        if high is not None:
            choices.append((code, display, "high", high, high / 10))
        if low is not None:
            choices.append((code, display, "low", low, low * 10))
    if not choices:
        raise NoTarget("vital_threshold is empty")
    code, display, column, old, new = rng.choice(choices)
    conn.execute(f"UPDATE vital_threshold SET {column} = ? WHERE loinc_code = ?", (new, code))
    return {"loinc_code": code, "vital": display, "column": column, "old": old, "new": new}


def unparsed_frequency(conn, rng):
    """An order's schedule is re-entered as free text the ETL can't parse,
    so frequency_hours is lost. Prefers an order that is behind on doses."""
    now = as_of(conn)
    behind, rest = [], []
    for request_id, freq in conn.execute(
            "SELECT r.request_id, r.frequency_hours FROM medication_request r "
            "JOIN patient p ON p.patient_id = r.patient_id "
            "WHERE p.deceased = 0 AND r.status = 'active' AND r.as_needed = 0 "
            "AND r.frequency_hours IS NOT NULL ORDER BY r.request_id"):
        last = conn.execute("SELECT max(given_at) FROM medication_admin WHERE request_id = ?",
                            (request_id,)).fetchone()[0]
        late = last is None or datetime.fromisoformat(last) + timedelta(hours=freq + 1) < now
        (behind if late else rest).append((request_id, freq))
    pool = behind or rest
    if not pool:
        raise NoTarget("no active scheduled orders")
    request_id, freq = rng.choice(pool)
    text = rng.choice(["q6-8h", "every 6 to 8 hours as tolerated", "BID-TID per MD"])
    old_text = conn.execute("SELECT dosage_text FROM medication_request WHERE request_id = ?",
                            (request_id,)).fetchone()[0]
    conn.execute("UPDATE medication_request SET frequency_hours = NULL, dosage_text = ? "
                 "WHERE request_id = ?", (text, request_id))
    return {"request_id": request_id, "old_frequency_hours": freq,
            "old_dosage_text": old_text, "new_dosage_text": text}


# name: (function, the symptom a user would report)
SCENARIOS = {
    "duplicate_patient": (duplicate_patient,
                          "The census count looks one too high, and someone with known "
                          "allergies is on the no-allergy worklist."),
    "missed_dose": (missed_dose,
                    "A medication that was on schedule this morning is suddenly overdue."),
    "bad_timestamp": (bad_timestamp,
                      "The vitals worklist shows a reading that doesn't make sense for today."),
    "changed_threshold": (changed_threshold,
                          "The abnormal vitals worklist changed size overnight, and nobody "
                          "changed the SQL."),
    "unparsed_frequency": (unparsed_frequency,
                           "A nurse says a patient's scheduled medication is overdue, but it "
                           "isn't on the overdue worklist."),
}


# ------------------------------------------------------------------ running

def drills_dir(db_path):
    return Path(db_path).parent / "drills"


def inject(db_path, name, seed=None):
    """Apply one scenario. Returns the drill id."""
    if not snapshot.clean_path(db_path).exists():
        sys.exit("No clean copy to reset to, so the drill couldn't be undone. "
                 "Run the ETL first.")
    function, _ = SCENARIOS[name]
    seed = seed if seed is not None else secrets.randbits(64)
    rng = random.Random(seed)
    drill_id = secrets.token_hex(3)
    applied_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    conn = sqlite3.connect(db_path, isolation_level=None)
    try:
        conn.execute("BEGIN")
        details = function(conn, rng)
        conn.execute("CREATE TABLE IF NOT EXISTS drill_log ("
                      "drill_id TEXT PRIMARY KEY, applied_at TEXT NOT NULL, note TEXT)")
        conn.execute("INSERT INTO drill_log VALUES (?, ?, ?)",
                     (drill_id, applied_at, "A drill is active. Find the problem, write it "
                      "up, then run scripts/reset_db.py to end it."))
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()

    folder = drills_dir(db_path)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{drill_id}.json").write_text(json.dumps(
        {"drill_id": drill_id, "scenario": name, "applied_at": applied_at,
         "seed": seed, "details": details}, indent=2), encoding="utf-8")
    return drill_id


def reveal(db_path, drill_id=None):
    folder = drills_dir(db_path)
    if drill_id:
        keys = [p for p in (folder / f"{drill_id}.json", folder / "history" / f"{drill_id}.json")
                if p.exists()]
    else:
        keys = sorted(folder.glob("*.json"))
    return [json.loads(p.read_text(encoding="utf-8")) for p in keys]


def main():
    parser = argparse.ArgumentParser(description="Apply a drill scenario to census.db.")
    parser.add_argument("scenario", nargs="?", choices=sorted(SCENARIOS))
    parser.add_argument("--random", action="store_true", help="apply a secret random scenario")
    parser.add_argument("--list", action="store_true", help="list scenarios")
    parser.add_argument("--reveal", nargs="?", const="", metavar="DRILL_ID",
                        help="show answer keys (active drills, or one drill by id)")
    parser.add_argument("--db", default=str(ROOT / "data" / "census.db"))
    args = parser.parse_args()

    if args.list:
        for name, (_, symptom) in SCENARIOS.items():
            print(f"{name:<20} {symptom}")
        return
    if args.reveal is not None:
        keys = reveal(args.db, args.reveal or None)
        if not keys:
            print("No answer keys found." if args.reveal else "No active drills.")
        for key in keys:
            print(json.dumps(key, indent=2))
        return
    if not (args.scenario or args.random):
        parser.error("name a scenario, or use --random, --list, or --reveal")

    name = args.scenario or random.SystemRandom().choice(sorted(SCENARIOS))
    try:
        drill_id = inject(args.db, name)
    except NoTarget as exc:
        sys.exit(f"Couldn't apply {name}: {exc}.")
    shown = "a secret scenario" if args.random else name
    print(f"Drill {drill_id} started ({shown}).")
    print("Investigate with your own SQL in the console. drill_log shows a drill is active.")
    print("When you've written up your finding: --reveal to check it, then reset_db.py to end it.")


if __name__ == "__main__":
    main()
