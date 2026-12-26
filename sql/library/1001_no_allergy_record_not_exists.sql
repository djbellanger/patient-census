-- Title:    #1001 No allergy record (NOT EXISTS)
-- Ask:      Which living patients have no allergy record at all? Same ask as the LEFT JOIN version, written the other common way.
-- Pattern:  anti-join, NOT EXISTS, correlated subquery
-- Gotchas:  No bugs hit. Traps to watch for:
--           The subquery must be correlated (WHERE a.patient_id = p.patient_id); without it, NOT EXISTS is false for everyone once any allergy exists.
--           Prefer NOT EXISTS over NOT IN: if the subquery returns a NULL, NOT IN returns no rows at all.
--           Should return exactly the same rows as the LEFT JOIN / IS NULL version; compare the counts.
-- Dialect:  NOT EXISTS (SELECT 1 FROM allergy a WHERE a.patient_id = p.patient_id) runs unchanged in Oracle and SQL Server.
--           Oracle: no AS before a table alias. Inside EXISTS, SELECT 1 needs no FROM dual.
--           If you add age: SQLite uses date math on strings; Oracle TRUNC(MONTHS_BETWEEN(:as_of, birth_date) / 12);
--           SQL Server DATEDIFF(year, ...) counts calendar-year boundaries, so subtract 1 when the birthday hasn't come yet.
-- Author:   Dennis Bellanger
-- Date:     2026-12-25

SELECT p.name, p.birth_date
FROM patient p
WHERE p.deceased = 0
  AND NOT EXISTS (
    SELECT 1 FROM allergy a
    WHERE a.patient_id = p.patient_id
  )
ORDER BY p.name;
