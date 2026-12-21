# Drill scenarios

Each scenario puts one realistic data problem into `data/census.db`. The descriptions are the symptom a user would report, the way a ticket would arrive. They never say which rows change, and every run picks a different target, so there are no answers in this repo.

| Scenario | What a user would report |
|---|---|
| `duplicate_patient` | The census count looks one too high, and someone with known allergies is on the no-allergy worklist. |
| `missed_dose` | A medication that was on schedule this morning is suddenly overdue. |
| `bad_timestamp` | The vitals worklist shows a reading that doesn't make sense for today. |
| `changed_threshold` | The abnormal vitals worklist changed size overnight, and nobody changed the SQL. |
| `unparsed_frequency` | A nurse says a patient's scheduled medication is overdue, but it isn't on the overdue worklist. |
| `high_crit_allergies` | Practice data, not a hidden problem: adds high-criticality allergies so ticket #1002 has cases to find. |

## Running a drill

```bash
python scripts/inject_scenario.py --list                 # this list
python scripts/inject_scenario.py missed_dose            # a named scenario
python scripts/inject_scenario.py --random               # a secret one
python scripts/inject_scenario.py --reveal               # answer key, after your write-up
python scripts/reset_db.py                               # end the drill, restore clean data
```

- `--random` picks only the hidden-problem scenarios, never practice data like `high_crit_allergies`.
- `drill_log` in the database shows that a drill is active, never what changed.
- Answer keys live in `data/drills/`, which is gitignored. Don't open them until you've written up your finding.
- A reset ends every active drill. Ended drills can still be checked with `--reveal <drill id>`.

See [PRACTICE.md](PRACTICE.md) for how a full practice shift works.
