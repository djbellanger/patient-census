# Day 2: Work your first ticket

Joel, analyst practice on synthetic data.

Ticket #1003, from Dana: "For staffing planning, can you tell me how many living patients we have in each age group: under 18, 18 to 64, and 65 and over? Split by sex if you can."

- [x] Restate the ask
- [x] Find the "today" this data uses
- [x] Write the query yourself
- [x] Reconcile the total
- [x] Reply to Dana, then save the query to your library

## What Dana needs, in your words

> You're needing patient counts by age group meaning under 18, 18-64, 65+ and then likely also split between male and female?

## Your SQL

```sql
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
```

## Your reply to Dana

> Hi Dana, we have 200 living patients as of December 21:
>
> - Under 18: 72 (36 female, 36 male)
> - 18 to 64: 111 (50 female, 61 male)
> - 65 and over: 17 (12 female, 5 male)
>
> Most are working-age adults, and about a third are children. Let me know if you'd like it broken down another way.
