-- Title:    #1003 Census by age band
-- Ask:      Hi, it's Dana from Nursing Leadership. For staffing planning, can you tell me how many living patients we have in each age group: under 18, 18 to 64, and 65 and over? Split by sex if you can.
-- Pattern:  CASE bucketing, GROUP BY
-- Gotchas:  Grouping by birth_date makes one row per birthday. Fix: make age groups with CASE, then group by that label.
--           Use the data's as_of date (2026-12-21), not today's date, or the ages change depending on when you run it.
--           Filter deceased = 0, because the ask is living patients only.
-- Dialect:  GROUP BY age_group uses the column's alias, which SQLite allows. SQL Server and Oracle before 23ai don't: repeat the whole CASE in GROUP BY, or build it in a CTE first.
--           ORDER BY age_group works in all three.
--           Dates are text here. If birth_date is a real DATE, Oracle needs DATE '2008-12-21'; SQL Server accepts '2008-12-21' or '20081221'.
-- Author:   Dennis Bellanger
-- Date:     2026-12-25

SELECT
  CASE
    WHEN birth_date > '2008-12-21' THEN 'Under 18'
    WHEN birth_date > '1961-12-21' THEN '18 to 64'
    ELSE '65 and over'
  END AS age_group,
  sex,
  COUNT(*) AS patients
FROM patient
WHERE deceased = 0
GROUP BY age_group, sex
ORDER BY age_group, sex;
