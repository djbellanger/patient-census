# Practice shift

How to work this repo like a shift as a clinical applications analyst. One shift takes about 30 to 60 minutes. Use the virtual environment's Python for every command (`.venv/Scripts/python.exe` on Windows, `.venv/bin/python` elsewhere); it's written `python` below.

**The rule: progress only counts when it's recorded in the app.** Talking a ticket through in a chat is practice. It becomes progress when the answer is on the Onboarding page or the query is in your library.

## 1. Clock in

```bash
scripts/clock_in.sh
```

On Windows, double-click **Wasatch Patient Census** instead. It gets the latest code, restores clean data, and opens the app. In its window, check that the reset ends with `After reset: ... (matches clean copy)`. If a drill is still active, it asks before ending it. Leave the window open while you work.

New here? Open **Onboarding** in the sidebar and create an account. It walks you through your first nine shifts and saves your answers. Forgot your password? Run `python scripts/onboarding_accounts.py --forgot your@email.com`.

## 2. Morning checks

Real analysts start with a quick look that the data is healthy before anyone calls.

- **Census page:** note the summary row (living patients and each worklist's count). Once your worklist SQL is written, record these numbers in your own notes as your **baseline**. A count that moves without a reason is the first sign of a problem.
- **SQL console, query tab:** `SELECT * FROM etl_run ORDER BY run_id DESC LIMIT 3` shows when the data last loaded and whether any file failed.
- `SELECT * FROM drill_log` should be empty at clock-in.

## 3. Get a ticket

Pick one:

- **System ticket:** answer the phone on **My shift**. These are incidents and work orders on a flowsheet you support: ask questions, build, test, get approval, go live, and close it out.
- **Request ticket:** take the next open ticket in [TICKETS.md](TICKETS.md). These are report requests, not data problems: write the query, check it, and save it to your library (its stub is already there).
- **Named drill:** ask for a ticket (in a Claude chat, or from a teammate). It names a scenario from [SCENARIOS.md](SCENARIOS.md) and describes the symptom the way a nurse or manager would. Apply it:
  ```bash
  python scripts/inject_scenario.py <scenario>
  ```
- **Mystery shift:** apply a secret scenario and find it from your morning checks alone:
  ```bash
  python scripts/inject_scenario.py --random
  ```

Each run picks a different target, so repeating a scenario is still real practice.

## 4. Investigate

Work only from the symptom and the data.

1. **Reproduce it.** Find the symptom on a page, or with a query in the console. If you can't reproduce it, you can't confirm a fix.
2. **Narrow it.** Which worklist, which table, which patient or order? Compare against your baseline counts.
3. **Find the cause.** Look at the rows themselves: duplicates, NULLs, values out of range, dates that don't fit, configuration that changed.
4. **Measure the impact.** How many patients or orders are affected, and on which worklists?

Every query you run is in the query log, which is your audit trail. If you get stuck, ask Claude Code for a hint. It will coach, not solve (see `CLAUDE.md`).

**Build your toolkit as you go.** When a query proves useful (a duplicate check, a count by table, a "latest row per patient" pattern), save it from the Query tab with "Save to library": a title, the ask in the requester's words, the pattern, and any gotchas you hit. Next shift, find it in the Library tab or in `sql/LIBRARY.md` (grouped by pattern) instead of rewriting it from memory. Saved queries are files in `sql/library/`, so resets never erase them; commit them to keep them on every machine.

## 5. Write it up

Close the ticket the way you would at work. During your first nine days, write it on the Onboarding page: it stays private until you publish that day to `docs/onboarding/`. After that, keep write-ups in your own notes.

```
Ticket:        (the symptom as reported)
Reproduced:    (the query or page that shows it, and what it returned)
Root cause:    (what is wrong in the data, and how you know)
Impact:        (which patients, orders, or worklists, and how many)
Fix:           (data fix, configuration fix, or a change to the build)
Prevention:    (a check or alert that would catch it next time)
Time spent:
```

## 6. Check your answer

```bash
python scripts/inject_scenario.py --reveal
```

Compare the answer key to your write-up. A miss is useful: note what check would have found it faster.

## 7. Clock out

Press **Clock out** in the app's sidebar. It lists work you haven't committed or pushed, and onboarding days you haven't published, stops the app, and restores clean data. It never commits for you. Stopping the app clears the query log, so save any query you want to keep first.

Always reset before writing or changing worklist SQL, so your queries are built against clean data. Ended drills can still be checked later with `--reveal <drill id>`.

## Between shifts: the worklist SQL

The four `sql/` stubs are the build work. Each header is the spec. Write a query, save the file, and the page picks it up on the next click; mistakes show SQLite's message on the page and in the query log. Ask Claude Code to review a query against its stub, and it will explain mistakes without rewriting your SQL.
