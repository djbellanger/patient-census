-- Title:    #1002 Two or more high-criticality allergies
-- Ask:      Which living patients have two or more high-criticality allergies? Show how many and which allergies.
-- Pattern:  JOIN, WHERE, GROUP BY, HAVING, GROUP_CONCAT
-- Gotchas:  COUNT inside WHERE: aggregates can't go in WHERE, because WHERE filters single rows before any grouping.
--           Fix: keep row filters (deceased = 0, criticality = 'high') in WHERE and move COUNT(*) >= 2 to HAVING.
--           Missing GROUP BY: with COUNT and no GROUP BY, SQLite squeezes everything into one row and picks an arbitrary patient.
--           Fix: GROUP BY the patient (patient_id, plus every other non-aggregated column in the SELECT).
--           COUNT(expr) counts false values: COUNT(criticality = 'high') counts the 0s too, because COUNT counts every non-NULL value and 0 is not NULL.
--           Fix: filter criticality = 'high' in WHERE and use COUNT(*), or use SUM(criticality = 'high').
--           NOT EXISTS flipped the logic: NOT EXISTS returns the patients with no matching row, the opposite of the ask.
--           Fix: an inner JOIN (or EXISTS) keeps the patients who do have the allergies.
-- Dialect:  GROUP_CONCAT(a.display, ', ') becomes Oracle LISTAGG(a.display, ', ') WITHIN GROUP (ORDER BY a.display)
--           and SQL Server 2017+ STRING_AGG(a.display, ', ') WITHIN GROUP (ORDER BY a.display). SQLite's GROUP_CONCAT order isn't guaranteed.
--           Oracle LISTAGG fails past 4000 bytes; 12.2+ can add ON OVERFLOW TRUNCATE.
--           GROUP BY is strict in both: every non-aggregated SELECT column must be in GROUP BY (Oracle ORA-00979, SQL Server error 8120); SQLite lets it slide.
--           SUM(criticality = 'high') is SQLite-only; elsewhere write SUM(CASE WHEN a.criticality = 'high' THEN 1 ELSE 0 END).
--           String compares: Oracle is case-sensitive ('high' vs 'High'); SQL Server usually isn't (depends on collation).
-- Author:   Dennis Bellanger
-- Date:     2026-12-25

SELECT p.name,
       COUNT(*) AS high_allergy_count,
       GROUP_CONCAT(a.display, ', ') AS high_allergies
FROM patient p
JOIN allergy a
  ON a.patient_id = p.patient_id
WHERE p.deceased = 0
  AND a.criticality = 'high'
GROUP BY p.patient_id, p.name
HAVING COUNT(*) >= 2
ORDER BY high_allergy_count DESC;
