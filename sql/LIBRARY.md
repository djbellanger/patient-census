# SQL library index

Table of contents for `sql/library/`, built from each file's header. The app rebuilds it on every save and delete. After editing a library file by hand, run `python scripts/library_index.py`. Don't edit this file by hand.

## All scripts

| Title | Purpose | Pattern | Status |
|---|---|---|---|
| [#1001 No allergy record (LEFT JOIN / IS NULL)](library/1001_no_allergy_record_left_join_is_null.sql) | Which living patients have no allergy record at all? We can't tell "no allergies" from "never asked", so they need follow-up. | anti-join, LEFT JOIN / IS NULL | SQL to add |
| [#1001 No allergy record (NOT EXISTS)](library/1001_no_allergy_record_not_exists.sql) | Which living patients have no allergy record at all? Same ask as the LEFT JOIN version, written the other common way. | anti-join, NOT EXISTS, correlated subquery | SQL to add |
| [#1002 Two or more high-criticality allergies](library/1002_two_or_more_high_criticality_allergies.sql) | Which living patients have two or more high-criticality allergies? Show how many and which allergies. | JOIN, WHERE, GROUP BY, HAVING, GROUP_CONCAT | SQL to add |
| [#1003 Census by age band](library/1003_census_by_age_band.sql) | Hi, it's Dana from Nursing Leadership. For staffing planning, can you tell me how many living patients we have in each age group: under 18, 18 to 64, and 65 and over? Split by sex if you can. | CASE bucketing, GROUP BY | SQL to add, Dialect to review |
| [#1004 Latest vital per patient](library/1004_latest_vital_per_patient.sql) | This is Kelly on med-surg. I need each patient's most recent heart rate reading and when it was taken. Just the latest one, not their whole history. | latest record per group, window function ROW_NUMBER, MAX subquery | SQL to add, Dialect to review |
| [#1005 30-day ED returns](library/1005_30_day_ed_returns.sql) | Quality team here, Raj. We're tracking bounce-backs. Which patients had an emergency visit and then came back to the emergency department within 30 days of it? Show both visit dates. | self-join, date math | SQL to add, Dialect to review |
| [#1006 Patient activity timeline](library/1006_patient_activity_timeline.sql) | Hi, Lena from Health Information Management. A patient's family requested a record review. For patient [ID], can you give me one list of everything that happened, encounters, medications given, and vitals, in date order? | UNION ALL | SQL to add, Dialect to review |
| [#1007 Average active meds by age band](library/1007_average_active_meds_by_age_band.sql) | Marcus from Pharmacy again. Are older patients on more medications? Give me the average number of active medication orders per patient for each age group. | CTE (WITH clause) | SQL to add, Dialect to review |

## By pattern

### anti-join

- [#1001 No allergy record (LEFT JOIN / IS NULL)](library/1001_no_allergy_record_left_join_is_null.sql): Which living patients have no allergy record at all? We can't tell "no allergies" from "never asked", so they need follow-up.
- [#1001 No allergy record (NOT EXISTS)](library/1001_no_allergy_record_not_exists.sql): Which living patients have no allergy record at all? Same ask as the LEFT JOIN version, written the other common way.

### CASE bucketing

- [#1003 Census by age band](library/1003_census_by_age_band.sql): Hi, it's Dana from Nursing Leadership. For staffing planning, can you tell me how many living patients we have in each age group: under 18, 18 to 64, and 65 and over? Split by sex if you can.

### correlated subquery

- [#1001 No allergy record (NOT EXISTS)](library/1001_no_allergy_record_not_exists.sql): Which living patients have no allergy record at all? Same ask as the LEFT JOIN version, written the other common way.

### CTE (WITH clause)

- [#1007 Average active meds by age band](library/1007_average_active_meds_by_age_band.sql): Marcus from Pharmacy again. Are older patients on more medications? Give me the average number of active medication orders per patient for each age group.

### date math

- [#1005 30-day ED returns](library/1005_30_day_ed_returns.sql): Quality team here, Raj. We're tracking bounce-backs. Which patients had an emergency visit and then came back to the emergency department within 30 days of it? Show both visit dates.

### GROUP BY

- [#1002 Two or more high-criticality allergies](library/1002_two_or_more_high_criticality_allergies.sql): Which living patients have two or more high-criticality allergies? Show how many and which allergies.
- [#1003 Census by age band](library/1003_census_by_age_band.sql): Hi, it's Dana from Nursing Leadership. For staffing planning, can you tell me how many living patients we have in each age group: under 18, 18 to 64, and 65 and over? Split by sex if you can.

### GROUP_CONCAT

- [#1002 Two or more high-criticality allergies](library/1002_two_or_more_high_criticality_allergies.sql): Which living patients have two or more high-criticality allergies? Show how many and which allergies.

### HAVING

- [#1002 Two or more high-criticality allergies](library/1002_two_or_more_high_criticality_allergies.sql): Which living patients have two or more high-criticality allergies? Show how many and which allergies.

### JOIN

- [#1002 Two or more high-criticality allergies](library/1002_two_or_more_high_criticality_allergies.sql): Which living patients have two or more high-criticality allergies? Show how many and which allergies.

### latest record per group

- [#1004 Latest vital per patient](library/1004_latest_vital_per_patient.sql): This is Kelly on med-surg. I need each patient's most recent heart rate reading and when it was taken. Just the latest one, not their whole history.

### LEFT JOIN / IS NULL

- [#1001 No allergy record (LEFT JOIN / IS NULL)](library/1001_no_allergy_record_left_join_is_null.sql): Which living patients have no allergy record at all? We can't tell "no allergies" from "never asked", so they need follow-up.

### MAX subquery

- [#1004 Latest vital per patient](library/1004_latest_vital_per_patient.sql): This is Kelly on med-surg. I need each patient's most recent heart rate reading and when it was taken. Just the latest one, not their whole history.

### NOT EXISTS

- [#1001 No allergy record (NOT EXISTS)](library/1001_no_allergy_record_not_exists.sql): Which living patients have no allergy record at all? Same ask as the LEFT JOIN version, written the other common way.

### self-join

- [#1005 30-day ED returns](library/1005_30_day_ed_returns.sql): Quality team here, Raj. We're tracking bounce-backs. Which patients had an emergency visit and then came back to the emergency department within 30 days of it? Show both visit dates.

### UNION ALL

- [#1006 Patient activity timeline](library/1006_patient_activity_timeline.sql): Hi, Lena from Health Information Management. A patient's family requested a record review. For patient [ID], can you give me one list of everything that happened, encounters, medications given, and vitals, in date order?

### WHERE

- [#1002 Two or more high-criticality allergies](library/1002_two_or_more_high_criticality_allergies.sql): Which living patients have two or more high-criticality allergies? Show how many and which allergies.

### window function ROW_NUMBER

- [#1004 Latest vital per patient](library/1004_latest_vital_per_patient.sql): This is Kelly on med-surg. I need each patient's most recent heart rate reading and when it was taken. Just the latest one, not their whole history.
