# SQL library

My saved queries (stories 8.1 and 8.2). Save from the SQL console's Query tab with "Save to library", or add a `.sql` file here by hand. Every file here shows up in the console's Library tab. `../LIBRARY.md` is the table of contents, grouped by pattern.

## Header

Every file opens with this header, then a blank line, then the query:

```sql
-- Title:    short name
-- Ask:      the request in plain English, as the requester would say it
-- Pattern:  the SQL pattern(s) used, separated by commas (anti-join, GROUP BY, HAVING, ...)
-- Gotchas:  bugs I hit or traps to watch for, and how they were fixed
--           (any field can run onto more lines like this one)
-- Dialect:  what changes in Oracle and SQL Server, e.g. GROUP_CONCAT -> LISTAGG / STRING_AGG
-- Author:   Dennis Bellanger
-- Date:     YYYY-MM-DD

SELECT ...
```

Leave Dialect blank if unsure; Claude fills it in on review.

## Rules

- Synthetic data and this project's table names only. No real patient data, no real hospital queries, no employer table names.
- After editing a file by hand, run `python scripts/library_index.py` to rebuild `../LIBRARY.md`. A test fails if the index is out of date.
- These are files, not database rows, so resets and reloads never erase them. Commit them to keep them on every machine.
