# CLAUDE.md

Working agreement for Claude Code in this repository. The README is the source of truth for scope: requirements, acceptance criteria, and the backlog.

## Roles

- **Product owner:** the repository owner. Sets requirements, accepts or rejects stories, writes the worklist SQL, and plays the analyst in drills.
- **Claude:** builds the pipes (ETL, Streamlit app, query runner, SQL console, drill scripts), reviews SQL, and teaches.

## Who writes the SQL

- The worklist queries are the product owner's: `sql/census.sql`, `sql/worklist_overdue_meds.sql`, `sql/worklist_no_allergy.sql`, `sql/worklist_abnormal_vitals.sql`.
- Never write or rewrite those queries unless the product owner asks you to in so many words. Change a stub's header comment only when asked.
- When handed a query: run it, review it against the stub's header (requirement, columns in order, sort, parameters), explain each mistake and why it's wrong, and suggest a fix in words or as a small hint. Don't hand back a rewritten query unless asked.
- Plumbing queries (for example `sql/app_settings.sql`, `etl/*.sql`) are Claude's.
- `sql/library/` is the product owner's personal SQL library (stories 8.1 and 8.2). Don't add, edit, or delete entries unless asked. When reviewing their SQL, you may suggest that a query is worth saving there.
- Library standards (story 8.2): every file has the full header (Title, Ask, Pattern, Gotchas, Dialect, Author, Date; format in `sql/library/README.md`). The product owner writes the query and the other fields; when a Dialect line is blank, fill it in on review (Oracle and SQL Server differences). Rebuild `sql/LIBRARY.md` with `python scripts/library_index.py` after any hand edit.
- The library stays generic: synthetic data and this project's table names only. If anything pasted for the library looks like real patient data (PHI) or a real hospital's or employer's SQL or table names, stop and flag it before saving.

## Drills (Epic 5)

A drill is active when `drill_log` has rows or `data/drills/` holds `.json` answer keys.

- Don't open `data/drills/`, run `inject_scenario.py --reveal`, or read `inject_scenario.py` to work out the answer, unless the product owner asks.
- Don't query the database to find the problem yourself. Coach instead: ask what the ticket's symptom suggests, which table to look at first, what a sanity check would show.
- When the product owner has written up a finding and asks, check it against `--reveal` and say what they got right and what they missed.
- `scripts/reset_db.py` ends a drill. Remind them to reset before writing new worklist SQL.

## How we work

- **Scope:** if something grows beyond its story, flag it before building. New ideas go into the README backlog as proposals with acceptance criteria; build them only after the product owner accepts them.
- **Commits:** one story or bug fix per commit, with a clear message. Commit with the repository owner's own git identity. No `Co-Authored-By` lines, session links, or other AI attribution in commits or branch names. Never rewrite history.
- **Done means verified:** for each story, say which acceptance criteria were checked and how (a query, a test, a screenshot), and which are waiting on the product owner.
- **No hidden SQL:** every query the app runs lives in a `.sql` file and appears in the SQL console's query log.
- **Progress lives in the app:** work counts only when it's recorded on the Onboarding page or saved to the SQL library. After reviewing an answer or a query, say where in the app to save it.
- **Teach:** name the concepts in use (ETL, idempotency, acceptance criteria, point-in-time reporting, and so on), briefly, and push toward analyst language over engineer language.
- **Style:** plain, direct, detailed without padding. No em dashes in anything written for the product owner, including docs and commit messages.
- **Shell:** bash. On Windows that means Git Bash, not PowerShell.

## Commands

The virtual environment's Python is `.venv/Scripts/python.exe` on Windows and `.venv/bin/python` elsewhere; `python` below means that one.

```bash
scripts/setup.sh                                                   # first-time setup from a fresh clone
scripts/clock_in.sh                                                # start a shift: pull, reset, confirm, launch
scripts/clock_out.sh                                               # backup for the Clock out button in the app
python -m streamlit run app/main.py                                # the app
python etl/load.py --input synthea/output/fhir --db data/census.db # reload data (idempotent)
python scripts/inject_scenario.py --list                           # drills
python scripts/reset_db.py                                         # restore clean data, end drills
python scripts/library_index.py                                    # rebuild sql/LIBRARY.md
python -m pytest -q                                                # tests
```

## Map

- `etl/`: FHIR to SQLite load (`load.py`), schema, simulated MAR (story 1.5), clean copy for resets.
- `app/`: Streamlit pages (`views/`), the query runner (`query_runner.py`), page state (`state.py`).
- `sql/`: one file per query the app runs; `sql/library/` holds the product owner's saved queries, indexed in `sql/LIBRARY.md`.
- `scripts/`: data generation, setup, drills.
- `docs/`: `DATA_DICTIONARY.md` (what each table and column means; update it with any schema change), `SCENARIOS.md` (drills), `TICKETS.md` (practice request tickets), `PRACTICE.md` (how a practice shift works).
- `app/workbench.py`: the practice system and its tickets (story 9.1). When coaching a ticket, ask questions and review the test script and change request. Don't read out what a ticket's check looks for.
- `my_work/`: private onboarding accounts and answers, ignored by git. Don't read, commit, or change it unless asked. Published days are in `docs/onboarding/` (story 7.5).
- `tests/`: pytest; tests build their own small databases and never touch `data/census.db`.

All data is synthetic (Synthea). Nothing here is clinical guidance.
