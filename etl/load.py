"""Story 1.2: load Synthea FHIR bundles into the SQLite reporting database.

Extract:   read each FHIR Bundle (one JSON file per patient).
Transform: flatten the nested FHIR resources into flat rows.
Load:      write the rows into the tables defined in etl/schema.sql.

The load is idempotent: every run rebuilds the clinical tables from scratch
inside a single transaction, so running it twice gives the same clinical
data as running it once, and a failed run leaves the previous database
untouched. Each run, success or failure, is recorded in etl_run.

Usage:
    python etl/load.py --input synthea/output/fhir --db data/census.db
"""

import argparse
import json
import re
import sqlite3
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import simulate_mar
import snapshot

HERE = Path(__file__).parent
SCHEMA = HERE / "schema.sql"                         # clinical tables, rebuilt each run
CONFIG_SCHEMA = HERE / "config_schema.sql"           # etl_run, vital_threshold: kept
SEED_THRESHOLDS = HERE / "seed_vital_threshold.sql"  # default thresholds

# Hours per FHIR Timing.repeat.periodUnit. Month and year are left out on
# purpose: they are not fixed lengths, so they are reported as unparsed.
PERIOD_HOURS = {"h": 1, "d": 24, "wk": 24 * 7}

# LOINC codes the worklists report on (README F4). When an observation
# carries several codes, one of these wins over the first one listed.
REPORTED_LOINC = {"8867-4", "8480-6", "8310-5", "59408-5", "9279-1"}


# ---------------------------------------------------------------- helpers

def ref_id(reference):
    """'urn:uuid:abc' or 'Patient/abc' -> 'abc'."""
    if not reference:
        return None
    return reference.split(":")[-1].split("/")[-1]


def first_coding(concept):
    """Return (code, display) from a CodeableConcept's first coding."""
    if not concept:
        return None, None
    codings = concept.get("coding") or [{}]
    code = codings[0].get("code")
    display = concept.get("text") or codings[0].get("display")
    return code, display


def clean_name(part):
    """Synthea appends digits to names ('Keila316'). Strip them for display."""
    return re.sub(r"\d+$", "", part)


def frequency_hours(dosage, stats):
    """Turn a FHIR dosage timing into 'hours between doses'.

    v1 supports the two shapes in the README: 'every N hours' and
    'N times per day' (in FHIR both are frequency + period + periodUnit).
    Anything else returns None and is counted as unparsed.
    """
    repeat = (dosage.get("timing") or {}).get("repeat")
    if not repeat:
        stats["unparsed_timing:(no timing on a scheduled order)"] += 1
        return None
    freq = repeat.get("frequency")
    period = repeat.get("period")
    unit = repeat.get("periodUnit")
    if freq and period and unit in PERIOD_HOURS:
        return period * PERIOD_HOURS[unit] / freq
    stats["unparsed_timing:" + json.dumps(repeat, sort_keys=True)] += 1
    return None


def observation_code(concept):
    """Pick the LOINC code to store for an observation.

    One reading can carry several codes. Synthea codes pulse oximetry as
    2708-6 (oxygen saturation in arterial blood) first and 59408-5 (SpO2 by
    pulse oximetry) second. If any code is one the worklists report on,
    keep that one; otherwise keep the first.
    """
    for coding in (concept or {}).get("coding", []):
        if coding.get("code") in REPORTED_LOINC:
            return coding["code"], coding.get("display")
    return first_coding(concept)


# ------------------------------------------------------------- transforms
# Each function takes one FHIR resource and returns a tuple matching the
# column order of its INSERT statement below.

def t_patient(r):
    name = (r.get("name") or [{}])[0]
    given = " ".join(clean_name(g) for g in name.get("given", []))
    family = clean_name(name.get("family", ""))
    deceased_at = r.get("deceasedDateTime")
    deceased = 1 if (deceased_at or r.get("deceasedBoolean")) else 0
    return (r["id"], f"{given} {family}".strip(), r.get("birthDate"),
            r.get("gender"), deceased, deceased_at)


def t_encounter(r):
    period = r.get("period", {})
    _, type_display = first_coding((r.get("type") or [None])[0])
    return (r["id"], ref_id(r["subject"]["reference"]),
            (r.get("class") or {}).get("code"), type_display,
            period.get("start"), period.get("end"))


def t_condition(r):
    code, display = first_coding(r.get("code"))
    status, _ = first_coding(r.get("clinicalStatus"))
    return (r["id"], ref_id(r["subject"]["reference"]), code, display,
            r.get("onsetDateTime"), status)


def t_allergy(r):
    code, display = first_coding(r.get("code"))
    return (r["id"], ref_id(r["patient"]["reference"]), code, display,
            r.get("criticality"))


def t_med_request(r, medications, stats):
    # The drug is either inline (medicationCodeableConcept) or points to a
    # separate Medication resource in the same bundle (medicationReference).
    if "medicationCodeableConcept" in r:
        code, display = first_coding(r["medicationCodeableConcept"])
    else:
        ref = r.get("medicationReference", {}).get("reference")
        code, display = medications.get(ref, (None, None))
        if code is None:
            stats["warn:unresolved_medication_reference"] += 1

    dosages = r.get("dosageInstruction") or [{}]
    dosage = dosages[0]
    as_needed = 1 if dosage.get("asNeededBoolean") else 0
    # Only a dosage that exists and isn't PRN is a scheduled order worth
    # parsing. Orders with no dosage instruction at all are left NULL.
    has_dosage = bool(r.get("dosageInstruction"))
    hours = frequency_hours(dosage, stats) if has_dosage and not as_needed else None
    return (r["id"], ref_id(r["subject"]["reference"]), code, display,
            r.get("status"), r.get("authoredOn"), as_needed,
            dosage.get("text"), hours)


def t_med_admin(r):
    code, display = first_coding(r.get("medicationCodeableConcept"))
    request_id = ref_id((r.get("request") or {}).get("reference"))
    return (r["id"], ref_id(r["subject"]["reference"]), request_id, code,
            display, r.get("effectiveDateTime"), "synthea", None, None)


def t_observation(r):
    """One FHIR Observation can become several rows.

    A blood pressure reading is a panel (LOINC 85354-9) whose systolic
    (8480-6) and diastolic (8462-4) values live in 'component'. Each
    component becomes its own row so worklists can query it by LOINC code.
    """
    patient_id = ref_id(r["subject"]["reference"])
    effective = r.get("effectiveDateTime") or (r.get("effectivePeriod") or {}).get("start")
    rows = []

    def row(obs_id, concept, source):
        loinc, display = observation_code(concept)
        value = value_text = unit = None
        if "valueQuantity" in source:
            value = source["valueQuantity"].get("value")
            unit = source["valueQuantity"].get("unit")
        elif "valueCodeableConcept" in source:
            _, value_text = first_coding(source["valueCodeableConcept"])
        elif "valueString" in source:
            value_text = source["valueString"]
        return (obs_id, patient_id, loinc, display, value, value_text, unit, effective)

    rows.append(row(r["id"], r.get("code"), r))
    for comp in r.get("component", []):
        loinc, _ = observation_code(comp.get("code"))
        rows.append(row(f"{r['id']}:{loinc}", comp.get("code"), comp))
    return rows


# ------------------------------------------------------------------- load

INSERTS = {
    "patient": "INSERT INTO patient VALUES (?,?,?,?,?,?)",
    "encounter": "INSERT INTO encounter VALUES (?,?,?,?,?,?)",
    "condition": "INSERT INTO condition VALUES (?,?,?,?,?,?)",
    "allergy": "INSERT INTO allergy VALUES (?,?,?,?,?)",
    "medication_request": "INSERT INTO medication_request VALUES (?,?,?,?,?,?,?,?,?)",
    "medication_admin": "INSERT INTO medication_admin VALUES (?,?,?,?,?,?,?,?,?)",
    "observation": "INSERT INTO observation VALUES (?,?,?,?,?,?,?,?)",
}


def transform_bundle(bundle, stats):
    """Turn one FHIR Bundle into {table: [rows]}."""
    rows = {table: [] for table in INSERTS}
    resources = [(e.get("fullUrl"), e["resource"]) for e in bundle.get("entry", [])]

    # Pass 1: index Medication resources so MedicationRequests can resolve them.
    medications = {url: first_coding(r.get("code"))
                   for url, r in resources if r["resourceType"] == "Medication"}

    # Pass 2: transform the resources the reporting database needs.
    for _, r in resources:
        kind = r["resourceType"]
        if kind == "Patient":
            rows["patient"].append(t_patient(r))
        elif kind == "Encounter":
            rows["encounter"].append(t_encounter(r))
        elif kind == "Condition":
            rows["condition"].append(t_condition(r))
        elif kind == "AllergyIntolerance":
            rows["allergy"].append(t_allergy(r))
        elif kind == "MedicationRequest":
            rows["medication_request"].append(t_med_request(r, medications, stats))
        elif kind == "MedicationAdministration":
            rows["medication_admin"].append(t_med_admin(r))
        elif kind == "Observation":
            rows["observation"].extend(t_observation(r))
        else:
            stats["skipped:" + kind] += 1
    return rows


def run_sql_file(conn, path):
    """Run each statement in a .sql file inside the current transaction.

    (sqlite3's executescript() would commit first, which breaks the
    all-or-nothing guarantee, so statements are run one at a time.)
    """
    statement = ""
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        statement += line
        if sqlite3.complete_statement(statement):
            conn.execute(statement)
            statement = ""


def now_utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def start_run(conn):
    """Story 1.3: record that a run started, committed straight away so
    even a run that crashes leaves a trace in etl_run."""
    run_sql_file(conn, CONFIG_SCHEMA)
    run_id = conn.execute("INSERT INTO etl_run (started_at) VALUES (?)",
                          (now_utc(),)).lastrowid
    conn.commit()
    return run_id


def finish_run(conn, run_id, rows_loaded, errors):
    conn.execute(
        "UPDATE etl_run SET finished_at = ?, rows_loaded = ?, errors = ? WHERE run_id = ?",
        (now_utc(), rows_loaded, "\n".join(errors) or None, run_id))
    conn.commit()


def load(input_dir, db_path, as_of=simulate_mar.DEFAULT_AS_OF):
    files = sorted(Path(input_dir).glob("*.json"))
    if not files:
        sys.exit(f"No .json files found in {input_dir}")

    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    # isolation_level=None: Python won't open transactions behind our back;
    # this code says exactly where each one begins and ends.
    conn = sqlite3.connect(db_path, isolation_level=None)
    stats = Counter()
    counts = Counter()
    errors = []

    conn.execute("BEGIN")
    run_id = start_run(conn)
    try:
        # One transaction for the whole refresh, schema included. If
        # anything below fails, the database is left exactly as it was.
        conn.execute("BEGIN")
        run_sql_file(conn, SCHEMA)
        for path in files:
            # A savepoint per file: if one file fails partway, undo just
            # that file's rows, record the error, and keep going.
            conn.execute("SAVEPOINT bundle")
            try:
                bundle = json.loads(path.read_text(encoding="utf-8"))
                rows = transform_bundle(bundle, stats)
                for table, table_rows in rows.items():
                    conn.executemany(INSERTS[table], table_rows)
                conn.execute("RELEASE bundle")
                for table, table_rows in rows.items():
                    counts[table] += len(table_rows)
            except (json.JSONDecodeError, KeyError, sqlite3.Error) as exc:
                conn.execute("ROLLBACK TO bundle")
                conn.execute("RELEASE bundle")
                errors.append(f"{path.name}: {type(exc).__name__}: {exc}")
        sim_stats = simulate_mar.simulate(conn, as_of)   # story 1.5
        counts["medication_admin"] += sum(v for k, v in sim_stats.items()
                                          if k.startswith("doses:") and "not_yet" not in k)
        stats.update(sim_stats)
        run_sql_file(conn, SEED_THRESHOLDS)
        conn.commit()
    except BaseException as exc:
        conn.rollback()
        finish_run(conn, run_id, 0, errors + [f"RUN FAILED: {type(exc).__name__}: {exc}"])
        conn.close()
        raise

    finish_run(conn, run_id, sum(counts.values()), errors)
    conn.close()
    snapshot.save_clean_copy(db_path)   # story 5.2: what reset_db.py restores
    return run_id, counts, stats, errors, len(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--input", required=True, help="folder of Synthea FHIR bundles")
    parser.add_argument("--db", default="data/census.db", help="SQLite file to (re)build")
    parser.add_argument("--as-of", default=simulate_mar.DEFAULT_AS_OF,
                        help="the fixed 'now' for the simulated MAR (story 1.5)")
    args = parser.parse_args()

    run_id, counts, stats, errors, n_files = load(args.input, args.db, args.as_of)

    print(f"Run {run_id}: loaded {n_files} bundles into {args.db}")
    print(f"Clean copy saved to {snapshot.clean_path(args.db)} (reset_db.py restores it)")
    for table in INSERTS:
        print(f"  {table:<20} {counts[table]:>8,} rows")
    unparsed = {k: v for k, v in stats.items() if k.startswith("unparsed_timing")}
    if unparsed:
        print(f"Unparsed medication timings: {sum(unparsed.values())}")
        for k, v in sorted(unparsed.items(), key=lambda kv: -kv[1]):
            print(f"  {v:>5}  {k.split(':', 1)[1]}")
    if stats["orders:total"]:
        print(f"Simulated MAR (story 1.5), as of {args.as_of}:")
        print(f"  {stats['orders:total']} eligible orders")
        for name in ("all_given", "overdue", "never_given"):
            print(f"    {name:<12} {stats['orders:' + name]:>4} orders")
        print(f"  {sum(stats['doses:' + b] for b in ('within_30', 'within_60', 'late'))} doses given")
        for name in ("within_30", "within_60", "late"):
            print(f"    {name:<12} {stats['doses:' + name]:>4} doses")
        if stats["doses:not_yet_given_at_as_of"]:
            print(f"  {stats['doses:not_yet_given_at_as_of']} due doses not yet given at as_of")
        if stats["note:overdue_downgraded_one_dose_window"]:
            print(f"  {stats['note:overdue_downgraded_one_dose_window']} overdue rolls counted as "
                  "all_given (only one dose was due in the window)")
    for k, v in stats.items():
        if k.startswith("warn:"):
            print(f"Warning: {k[5:]} x{v}")
    if errors:
        print(f"{len(errors)} file(s) failed:")
        for e in errors:
            print("  " + e)


if __name__ == "__main__":
    main()
