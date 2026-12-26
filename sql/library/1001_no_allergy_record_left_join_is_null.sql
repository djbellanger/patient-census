-- Title:    #1001 No allergy record (LEFT JOIN / IS NULL)
-- Ask:      Which living patients have no allergy record at all? We can't tell "no allergies" from "never asked", so they need follow-up.
-- Pattern:  anti-join, LEFT JOIN / IS NULL
-- Gotchas:  No bugs hit. Traps to watch for:
--           Test IS NULL on the right table's key (allergy.allergy_id), a column that is never NULL in a real row;
--           testing a nullable column like criticality also returns patients whose allergy row has that column blank.
--           Keep extra conditions on the allergy table in the ON clause; in WHERE they turn the LEFT JOIN back into an inner join.
-- Dialect:  LEFT JOIN ... WHERE a.allergy_id IS NULL runs unchanged in Oracle and SQL Server.
--           Oracle: no AS before a table alias (FROM patient p, not FROM patient AS p).
--           Boolean flags: deceased = 0 works where the column is a number; check the flag's type and values first.
--           If you add age: SQLite uses date math on strings; Oracle TRUNC(MONTHS_BETWEEN(:as_of, birth_date) / 12);
--           SQL Server DATEDIFF(year, ...) counts calendar-year boundaries, so subtract 1 when the birthday hasn't come yet.
-- Author:   Dennis Bellanger
-- Date:     2026-12-25

SELECT p.name, p.birth_date
FROM patient p
LEFT JOIN allergy a
  ON a.patient_id = p.patient_id
WHERE p.deceased = 0
  AND a.allergy_id IS NULL
ORDER BY p.name;
