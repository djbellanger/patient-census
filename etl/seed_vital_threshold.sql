-- Story 1.4: default abnormal-vitals thresholds (adult reference ranges).
-- DEMONSTRATION ONLY. These are not clinical guidance.
--
-- INSERT OR IGNORE: a code that already has a row keeps it. Rerunning the
-- ETL fills in missing defaults but never overwrites a threshold someone
-- has changed. To restore a default, delete its row and rerun the ETL.

INSERT OR IGNORE INTO vital_threshold (loinc_code, display, low, high, unit) VALUES
    ('8867-4',  'Heart rate',              60,   100,  '/min'),
    ('8480-6',  'Systolic blood pressure', 90,   140,  'mm[Hg]'),
    ('8310-5',  'Body temperature',        36.0, 38.0, 'Cel'),
    ('59408-5', 'Oxygen saturation (SpO2)',92,   NULL, '%'),
    ('9279-1',  'Respiratory rate',        12,   20,   '/min');
