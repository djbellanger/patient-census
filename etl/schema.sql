-- Reporting database schema (v1).
-- One table per FHIR resource type the app uses. FHIR is nested JSON;
-- these tables are flat rows, which is what makes SQL worklists possible.
-- The ETL drops and rebuilds these tables on every run (a full refresh).

DROP TABLE IF EXISTS drill_log;
DROP TABLE IF EXISTS simulation_setting;
DROP TABLE IF EXISTS observation;
DROP TABLE IF EXISTS medication_admin;
DROP TABLE IF EXISTS medication_request;
DROP TABLE IF EXISTS allergy;
DROP TABLE IF EXISTS condition;
DROP TABLE IF EXISTS encounter;
DROP TABLE IF EXISTS patient;

CREATE TABLE patient (
    patient_id   TEXT PRIMARY KEY,   -- FHIR Patient.id
    name         TEXT NOT NULL,      -- "Given Family", Synthea's number suffixes removed
    birth_date   TEXT,               -- YYYY-MM-DD
    sex          TEXT,               -- FHIR administrative gender: male, female, other, unknown
    deceased     INTEGER NOT NULL,   -- 1 if the patient has died, else 0
    deceased_at  TEXT                -- date and time of death, if any
);

CREATE TABLE encounter (
    encounter_id TEXT PRIMARY KEY,
    patient_id   TEXT NOT NULL REFERENCES patient(patient_id),
    class        TEXT,               -- AMB (outpatient), IMP (inpatient), EMER, etc.
    type_display TEXT,               -- e.g. "General examination of patient"
    start_at     TEXT,
    end_at       TEXT
);

CREATE TABLE condition (
    condition_id TEXT PRIMARY KEY,
    patient_id   TEXT NOT NULL REFERENCES patient(patient_id),
    code         TEXT,               -- SNOMED CT code
    display      TEXT,
    onset        TEXT,
    status       TEXT                -- clinical status: active, resolved, ...
);

CREATE TABLE allergy (
    allergy_id   TEXT PRIMARY KEY,
    patient_id   TEXT NOT NULL REFERENCES patient(patient_id),
    code         TEXT,
    display      TEXT,
    criticality  TEXT                -- low, high, unable-to-assess
);

CREATE TABLE medication_request (
    request_id      TEXT PRIMARY KEY,
    patient_id      TEXT NOT NULL REFERENCES patient(patient_id),
    med_code        TEXT,            -- RxNorm code
    med_display     TEXT,
    status          TEXT,            -- active, completed, stopped, ...
    authored_on     TEXT,
    as_needed       INTEGER,         -- 1 = PRN ("as needed"), not on a schedule
    dosage_text     TEXT,            -- the free-text sig, kept for checking the parse
    frequency_hours REAL             -- hours between doses; NULL if not parsed
);

CREATE TABLE medication_admin (
    admin_id     TEXT PRIMARY KEY,
    patient_id   TEXT NOT NULL REFERENCES patient(patient_id),
    request_id   TEXT,               -- link to the order; NULL when the source gives none
    med_code     TEXT,
    med_display  TEXT,
    given_at     TEXT,
    source       TEXT NOT NULL,      -- 'synthea' (from FHIR) or 'simulated' (story 1.5)
    scheduled_at TEXT,               -- when the dose was due; simulated rows only
    timeliness   TEXT                -- within_30, within_60, late; simulated rows only
);

CREATE TABLE observation (
    obs_id       TEXT PRIMARY KEY,   -- FHIR id; panel components get "<id>:<loinc>"
    patient_id   TEXT NOT NULL REFERENCES patient(patient_id),
    loinc_code   TEXT,
    display      TEXT,
    value        REAL,               -- numeric result, if numeric
    value_text   TEXT,               -- coded or text result, if not numeric
    unit         TEXT,
    effective_at TEXT
);

-- Story 5.1: drills write here. Empty after every load and every reset,
-- so "SELECT * FROM drill_log" returns no rows when no drill is active.
CREATE TABLE drill_log (
    drill_id     TEXT PRIMARY KEY,
    applied_at   TEXT NOT NULL,
    note         TEXT
);

-- Story 1.5: settings of the simulated MAR. One row, rebuilt every run.
CREATE TABLE simulation_setting (
    as_of        TEXT NOT NULL,      -- the fixed "now" the simulation and F2 use
    window_hours INTEGER NOT NULL,   -- how far back before as_of doses are simulated
    seed         INTEGER NOT NULL    -- random seed: same seed, same doses
);

CREATE INDEX idx_medadmin_request    ON medication_admin(request_id, given_at);
CREATE INDEX idx_encounter_patient   ON encounter(patient_id);
CREATE INDEX idx_condition_patient   ON condition(patient_id);
CREATE INDEX idx_allergy_patient     ON allergy(patient_id);
CREATE INDEX idx_medreq_patient      ON medication_request(patient_id);
CREATE INDEX idx_medadmin_patient    ON medication_admin(patient_id);
CREATE INDEX idx_obs_patient_loinc   ON observation(patient_id, loinc_code, effective_at);
