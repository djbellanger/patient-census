-- Tables that outlive a reload. etl/schema.sql drops and rebuilds the
-- clinical tables every run; these are only created if missing, so their
-- rows survive: the run history, and thresholds a user has edited.

-- Story 1.3: one row per ETL run, success or failure (an audit trail).
CREATE TABLE IF NOT EXISTS etl_run (
    run_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at   TEXT NOT NULL,      -- UTC, ISO 8601
    finished_at  TEXT,               -- NULL means the run never finished
    rows_loaded  INTEGER,            -- total rows across all clinical tables
    errors       TEXT                -- one line per failed file; NULL if none
);

-- Story 1.4: abnormal-vitals thresholds. Data, not code, so changing a
-- threshold here changes the worklist without touching the app.
CREATE TABLE IF NOT EXISTS vital_threshold (
    loinc_code   TEXT PRIMARY KEY,
    display      TEXT NOT NULL,
    low          REAL,               -- flag if value < low
    high         REAL,               -- flag if value > high
    unit         TEXT                -- UCUM unit the values are stored in
);
