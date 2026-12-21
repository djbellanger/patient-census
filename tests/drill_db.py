"""A small reporting database for drill tests: the real schema, a handful
of made-up rows, a simulated MAR, and the default thresholds. Built with
the ETL's own code so it has the same shape as census.db."""

import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "etl"))
import load  # noqa: E402
import simulate_mar  # noqa: E402
import snapshot  # noqa: E402


def build(folder):
    db = Path(folder) / "census.db"
    conn = sqlite3.connect(db, isolation_level=None)
    conn.execute("BEGIN")
    for f in (load.CONFIG_SCHEMA, load.SCHEMA):
        load.run_sql_file(conn, f)
    patients = [(f"p{i}", f"Patient {i}", f"19{50 + i}-03-0{i % 9 + 1}",
                 "female" if i % 2 else "male", 0, None) for i in range(1, 9)]
    conn.executemany("INSERT INTO patient VALUES (?,?,?,?,?,?)", patients)
    conn.execute("INSERT INTO patient VALUES ('p9','Patient 9','1940-01-01','male',1,'2026-01-01')")
    conn.executemany("INSERT INTO allergy VALUES (?,?,?,?,?)", [
        ("a1", "p1", "111", "Peanut", "high"),
        ("a2", "p2", "222", "Latex", "low"),
        ("a3", "p3", "333", "Shellfish", "low")])
    for i in range(1, 9):
        conn.execute("INSERT INTO medication_request VALUES (?,?,?,?,?,?,?,?,?)",
                     (f"r{i}", f"p{i}", "314076", "lisinopril 10 MG Oral Tablet", "active",
                      "2026-11-01T08:00:00+00:00", 0, None, 6.0))
        for n, (value, when) in enumerate([(130, "2026-10-01T09:00:00+00:00"),
                                           (75, "2026-12-01T09:00:00+00:00")]):
            conn.execute("INSERT INTO observation VALUES (?,?,?,?,?,?,?,?)",
                         (f"o{i}-{n}", f"p{i}", "8867-4", "Heart rate", value, None,
                          "/min", when))
    simulate_mar.simulate(conn)
    load.run_sql_file(conn, load.SEED_THRESHOLDS)
    conn.execute("COMMIT")
    conn.close()
    snapshot.save_clean_copy(db)
    return db
