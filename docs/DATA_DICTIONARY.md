# Data dictionary

What each table in the reporting database means, in plain English. Look here before you explain a number.

- **One row is** (the grain): what a single row counts. Know it before you use `COUNT(*)`.
- **Same patient twice?** If yes, counting rows is not counting patients. Use `COUNT(DISTINCT patient_id)`.
- **Gotchas:** ways the data can mislead you.

The app shows this file on its Data dictionary page. A test fails if a table or column in `etl/schema.sql` or `etl/config_schema.sql` is missing here.

## patient

**One row is:** one patient

**Same patient twice?** No

| Column | What it means |
|---|---|
| `patient_id` | The patient's unique ID (primary key). Other clinical tables point back to it. |
| `name` | Given and family name. The numbers Synthea adds to names are removed. |
| `birth_date` | Date of birth, YYYY-MM-DD. Age is not stored, so you calculate it. |
| `sex` | Administrative gender from the source: male, female, other, or unknown. |
| `deceased` | 1 if the patient has died, 0 if living. |
| `deceased_at` | Date and time of death. Blank for living patients. |

**Gotchas**

- The table includes patients who have died. A request about current patients usually needs `deceased = 0`.
- Calculate age as of `simulation_setting.as_of`, not your computer's date.

## encounter

**One row is:** one visit

**Same patient twice?** Yes, once per visit

| Column | What it means |
|---|---|
| `encounter_id` | The visit's unique ID (primary key). |
| `patient_id` | The patient who had the visit (foreign key to `patient`). |
| `class` | The kind of visit, as a code: AMB outpatient, EMER emergency, IMP inpatient, HH home health, VR virtual. |
| `type_display` | A readable description of the visit, such as "General examination of patient". |
| `start_at` | When the visit started. |
| `end_at` | When the visit ended. |

**Gotchas**

- Visits include office, home, and virtual visits, not only hospital stays. Filter on `class` when the request is about one kind.

## condition

**Status:** needs my review

**One row is:** one diagnosis or finding recorded for one patient

**Same patient twice?** Yes, once per recorded condition

| Column | What it means |
|---|---|
| `condition_id` | The record's unique ID (primary key). |
| `patient_id` | The patient who has or had the condition (foreign key to `patient`). |
| `code` | The SNOMED CT code for the condition. |
| `display` | The condition's name in words. |
| `onset` | When the condition began. |
| `status` | Clinical status, such as active or resolved. |

**Gotchas**

- Resolved conditions stay in the table. For current problems, filter on `status = 'active'`.
- The same condition can be recorded more than once for a patient, such as a repeat infection.
- Not every row is a disease. Synthea also records reminders and social findings here, such as "Medication review due" and employment status, and they add to condition counts.

## allergy

**One row is:** one allergy for one patient

**Same patient twice?** Yes, once per allergy

| Column | What it means |
|---|---|
| `allergy_id` | The record's unique ID (primary key). |
| `patient_id` | The patient with the allergy (foreign key to `patient`). |
| `code` | The code for the substance. |
| `display` | The substance's name in words. |
| `criticality` | How dangerous a future reaction could be: low, high, or unable-to-assess. |

**Gotchas**

- Criticality is not severity. Severity is how bad a past reaction was, and this table does not hold it.
- No row does not mean no allergies. It can also mean nobody asked.
- Ten patients with the same allergy are ten rows.

## medication_request

**One row is:** one medication order

**Same patient twice?** Yes, once per order

| Column | What it means |
|---|---|
| `request_id` | The order's unique ID (primary key). |
| `patient_id` | The patient the order is for (foreign key to `patient`). |
| `med_code` | The RxNorm code for the medication. |
| `med_display` | The medication's name, strength, and form in words. |
| `status` | Where the order stands, such as active, completed, or stopped. |
| `authored_on` | When the order was written. |
| `as_needed` | 1 if the order is PRN (taken only when needed), otherwise 0. |
| `dosage_text` | The dosage instructions as free text. |
| `frequency_hours` | Hours between scheduled doses. Blank if the order is PRN or gives no timing the load can read. |

**Gotchas**

- An order is not a dose. Doses given are in `medication_admin`.
- `as_needed = 0` does not prove the order has a schedule. Many of those orders have a blank `frequency_hours`, so check both columns.
- Joining orders to doses and counting rows counts doses, not orders (fan-out). Use `COUNT(DISTINCT request_id)` to count orders.

## medication_admin

**One row is:** one dose given

**Same patient twice?** Yes, once per dose

| Column | What it means |
|---|---|
| `admin_id` | The dose record's unique ID (primary key). |
| `patient_id` | The patient who got the dose (foreign key to `patient`). |
| `request_id` | The order the dose belongs to (matches `medication_request`). Blank when the source gives no link. |
| `med_code` | The code for the medication given. |
| `med_display` | The medication's name in words. |
| `given_at` | When the dose was given. |
| `source` | Where the record came from: `synthea` (the source files) or `simulated` (added by this project's load). |
| `scheduled_at` | When the dose was due. Simulated rows only. |
| `timeliness` | How close to schedule the dose was given: `within_30` or `within_60` minutes, or `late` (more than 60). Simulated rows only. |

**Gotchas**

- `source` is where the record came from, not who gave the dose. This table does not say who gave it.
- Synthea doses have no `request_id`. That is a gap in the source data, not doses given without an order.
- The same `request_id` repeats, once for each dose of that order.
- Joining orders to doses and counting rows counts doses, not orders (fan-out).
- Only given doses are here. A missed dose has no row, so you find it by what is absent.

## observation

**Status:** needs my review

**One row is:** one recorded result for one patient, such as a vital sign, a lab, or a survey answer

**Same patient twice?** Yes, once per result

| Column | What it means |
|---|---|
| `obs_id` | The result's unique ID (primary key). Parts of a panel are stored as `<id>:<loinc>`. |
| `patient_id` | The patient the result is for (foreign key to `patient`). |
| `loinc_code` | The LOINC code for what was measured. Heart rate is 8867-4. |
| `display` | What was measured, in words. |
| `value` | The result, when it is a number. |
| `value_text` | The result, when it is words instead of a number. |
| `unit` | The unit for `value`, such as `/min` or `mm[Hg]`. |
| `effective_at` | When the measurement was taken. |

**Gotchas**

- This table mixes vitals, labs, and survey answers. Filter on `loinc_code` first.
- A blood pressure reading becomes three rows: the panel itself, systolic, and diastolic. The panel row has no value of its own.
- It holds the full history. "Latest" takes extra work in your query.

## vital_threshold

**Status:** needs my review

**One row is:** one vital sign's normal range

**Same patient twice?** Not a patient table

| Column | What it means |
|---|---|
| `loinc_code` | The LOINC code of the vital sign (primary key). Matches `observation.loinc_code`. |
| `display` | The vital sign's name. |
| `low` | Values below this are abnormal. Blank means no low limit. |
| `high` | Values above this are abnormal. Blank means no high limit. |
| `unit` | The unit the limits are in. |

**Gotchas**

- These are adult ranges for demonstration, not clinical guidance. Children's normal ranges differ.
- This is configuration. Changing a row changes the abnormal vitals worklist without touching its SQL.
- Edited values survive a data reload. `reset_db.py` puts back the values from the last load.

## simulation_setting

**Status:** needs my review

**One row is:** the settings for the simulated doses (the table has only one row)

**Same patient twice?** Not a patient table

| Column | What it means |
|---|---|
| `as_of` | The fixed "now" this project uses, in UTC. |
| `window_hours` | How many hours before `as_of` doses were simulated for. |
| `seed` | The random seed. The same seed gives the same doses on every load. |

**Gotchas**

- Use `as_of` as today's date in your queries. The computer's clock will give you different answers over time.
- `as_of` is in UTC, but clinical times carry their own offset, such as `-07:00`. Convert both with `julianday()` or `datetime()` before comparing them.

## etl_run

**Status:** needs my review

**One row is:** one run of the data load, whether it worked or failed

**Same patient twice?** Not a patient table

| Column | What it means |
|---|---|
| `run_id` | The run's number (primary key). Higher is newer. |
| `started_at` | When the run started, in UTC. |
| `finished_at` | When the run ended, in UTC. Blank means it never finished. |
| `rows_loaded` | Total rows loaded across the clinical tables. |
| `errors` | One line per file that failed. Blank if there were none. |

**Gotchas**

- A finished run is not always a clean one. Check `errors` too.

## drill_log

**Status:** needs my review

**One row is:** one practice drill applied to this database

**Same patient twice?** Not a patient table

| Column | What it means |
|---|---|
| `drill_id` | The drill's unique ID (primary key). |
| `applied_at` | When the drill was applied. |
| `note` | A short note that a drill is active. It never says what changed. |

**Gotchas**

- This table should be empty when you clock in. If it has rows, some data was changed on purpose for practice.
