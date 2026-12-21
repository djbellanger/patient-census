-- Tables that outlive a reload. etl/schema.sql drops and rebuilds the
-- clinical tables every run; these are only created if missing, so their
-- rows survive.

-- Story 1.3: one row per ETL run, success or failure (an audit trail).
CREATE TABLE IF NOT EXISTS etl_run (
    run_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at   TEXT NOT NULL,      -- UTC, ISO 8601
    finished_at  TEXT,               -- NULL means the run never finished
    rows_loaded  INTEGER,            -- total rows across all clinical tables
    errors       TEXT                -- one line per failed file; NULL if none
);
