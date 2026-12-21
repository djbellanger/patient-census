# SQL library index

Table of contents for `sql/library/`, built from each file's header. The app rebuilds it on every save and delete. After editing a library file by hand, run `python scripts/library_index.py`. Don't edit this file by hand.

## All scripts

| Title | Purpose | Pattern | Status |
|---|---|---|---|
| [#1001 No allergy record (LEFT JOIN / IS NULL)](library/1001_no_allergy_record_left_join_is_null.sql) | Which living patients have no allergy record at all? We can't tell "no allergies" from "never asked", so they need follow-up. | anti-join, LEFT JOIN / IS NULL | SQL to add |
| [#1001 No allergy record (NOT EXISTS)](library/1001_no_allergy_record_not_exists.sql) | Which living patients have no allergy record at all? Same ask as the LEFT JOIN version, written the other common way. | anti-join, NOT EXISTS, correlated subquery | SQL to add |
| [#1002 Two or more high-criticality allergies](library/1002_two_or_more_high_criticality_allergies.sql) | Which living patients have two or more high-criticality allergies? Show how many and which allergies. | JOIN, WHERE, GROUP BY, HAVING, GROUP_CONCAT | SQL to add |

## By pattern

### anti-join

- [#1001 No allergy record (LEFT JOIN / IS NULL)](library/1001_no_allergy_record_left_join_is_null.sql): Which living patients have no allergy record at all? We can't tell "no allergies" from "never asked", so they need follow-up.
- [#1001 No allergy record (NOT EXISTS)](library/1001_no_allergy_record_not_exists.sql): Which living patients have no allergy record at all? Same ask as the LEFT JOIN version, written the other common way.

### correlated subquery

- [#1001 No allergy record (NOT EXISTS)](library/1001_no_allergy_record_not_exists.sql): Which living patients have no allergy record at all? Same ask as the LEFT JOIN version, written the other common way.

### GROUP BY

- [#1002 Two or more high-criticality allergies](library/1002_two_or_more_high_criticality_allergies.sql): Which living patients have two or more high-criticality allergies? Show how many and which allergies.

### GROUP_CONCAT

- [#1002 Two or more high-criticality allergies](library/1002_two_or_more_high_criticality_allergies.sql): Which living patients have two or more high-criticality allergies? Show how many and which allergies.

### HAVING

- [#1002 Two or more high-criticality allergies](library/1002_two_or_more_high_criticality_allergies.sql): Which living patients have two or more high-criticality allergies? Show how many and which allergies.

### JOIN

- [#1002 Two or more high-criticality allergies](library/1002_two_or_more_high_criticality_allergies.sql): Which living patients have two or more high-criticality allergies? Show how many and which allergies.

### LEFT JOIN / IS NULL

- [#1001 No allergy record (LEFT JOIN / IS NULL)](library/1001_no_allergy_record_left_join_is_null.sql): Which living patients have no allergy record at all? We can't tell "no allergies" from "never asked", so they need follow-up.

### NOT EXISTS

- [#1001 No allergy record (NOT EXISTS)](library/1001_no_allergy_record_not_exists.sql): Which living patients have no allergy record at all? Same ask as the LEFT JOIN version, written the other common way.

### WHERE

- [#1002 Two or more high-criticality allergies](library/1002_two_or_more_high_criticality_allergies.sql): Which living patients have two or more high-criticality allergies? Show how many and which allergies.
