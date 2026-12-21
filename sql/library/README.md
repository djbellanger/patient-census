# SQL library

My saved queries (story 8.1). Save from the SQL console's Query tab with "Save to library", or drop a `.sql` file here by hand. Every file here shows up in the console's Library tab.

Each file starts with a short header:

```sql
-- name: Patients with no encounters
-- description: Living patients who have never had a visit
-- saved: 2026-12-21

SELECT ...
```

A file without the header still works; its file name is used as the name. These are files, not database rows, so resets and reloads never erase them. Commit them to keep them on every machine.
