# Practice tickets

Tickets the way they'd arrive from a requester. Each one names the SQL pattern it practices. No SQL and no answers here: write the query yourself in the SQL console, then save it to your library (see [PRACTICE.md](PRACTICE.md)). Each ticket already has a header-only stub in `sql/library/`, marked "SQL to add".

"Today" in this data is the fixed date in `simulation_setting.as_of` (2026-12-21 12:00 UTC), not your computer's clock.

**Suggested order:** #1003, #1004, #1005, #1007, #1006.

## Done

| Ticket | Pattern | Notes |
|---|---|---|
| #1001 No allergy record | anti-join (LEFT JOIN / IS NULL, NOT EXISTS) | In the library, two versions. |
| #1002 Two or more high-criticality allergies | JOIN, WHERE, GROUP BY, HAVING, GROUP_CONCAT | Synthea's allergies are all low criticality. Run `python scripts/inject_scenario.py high_crit_allergies` first, check with `--reveal`, end with `scripts/reset_db.py`. |

## Open

### #1003 Census by age band

**Pattern:** CASE bucketing + GROUP BY

> Hi, it's Dana from Nursing Leadership. For staffing planning, can you tell me how many living patients we have in each age group: under 18, 18 to 64, and 65 and over? Split by sex if you can.

### #1004 Latest vital per patient

**Pattern:** latest record per group (window function ROW_NUMBER, or a MAX subquery)

> This is Kelly on med-surg. I need each patient's most recent heart rate reading and when it was taken. Just the latest one, not their whole history.

### #1005 30-day ED returns

**Pattern:** self-join + date math

> Quality team here, Raj. We're tracking bounce-backs. Which patients had an emergency visit and then came back to the emergency department within 30 days of it? Show both visit dates.

### #1006 Patient activity timeline

**Pattern:** UNION ALL

> Hi, Lena from Health Information Management. A patient's family requested a record review. For patient [ID], can you give me one list of everything that happened, encounters, medications given, and vitals, in date order?

### #1007 Average active meds by age band

**Pattern:** CTE (WITH clause)

> Marcus from Pharmacy again. Are older patients on more medications? Give me the average number of active medication orders per patient for each age group.
