"""Story 1.5: simulate an inpatient medication administration record (MAR).

Synthea links none of its administrations to an order, so the overdue
medications worklist (F2) would have nothing to work with. This step adds
a dose history for each active scheduled order, following the rules in
the README's "Story 1.5" section.

Simulated rows are added next to Synthea's own administrations, never in
place of them, and are marked source = 'simulated'.

Every random choice comes from a generator seeded with (seed, request_id),
so each order's history is the same on every reload, and adding or
removing one order doesn't change any other order's history.
"""

import random
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

ELIGIBLE_ORDERS = Path(__file__).with_name("sim_eligible_orders.sql")

DEFAULT_AS_OF = "2026-12-21T12:00:00+00:00"
WINDOW_HOURS = 72
SEED = 42

# Order scenarios: (name, share of orders)
SCENARIOS = [("all_given", 0.70), ("overdue", 0.20), ("never_given", 0.10)]

# Dose timeliness bands: (flag, share of given doses, minutes off schedule)
BANDS = [("within_30", 0.70, (-30, 30)),
         ("within_60", 0.20, (31, 60)),
         ("late", 0.10, (61, 180))]


def iso(dt):
    """Same text format Synthea uses, so dates compare correctly as strings."""
    return dt.isoformat(timespec="seconds")


def pick(rng, choices):
    """Pick from [(name, share, ...)] using the shares as weights."""
    roll = rng.random()
    total = 0.0
    for choice in choices:
        total += choice[1]
        if roll < total:
            return choice
    return choices[-1]


def timeliness(minutes_off):
    """Flag a dose by how far from schedule it was given."""
    if abs(minutes_off) <= 30:
        return "within_30"
    if abs(minutes_off) <= 60:
        return "within_60"
    return "late"


def schedule_for(order, as_of, window_hours):
    """Due times inside the window, counted from the order's own start.

    An order is due every frequency_hours from authored_on, so each order
    has its own rhythm. Only due times inside the window (the
    window_hours before as_of, up to as_of) are kept.
    """
    authored = datetime.fromisoformat(order["authored_on"])
    window_start = as_of - timedelta(hours=window_hours)
    step = timedelta(hours=order["frequency_hours"])
    # Jump to the first due time at or after the window start.
    if authored < window_start:
        steps_before = -((authored - window_start) // step)  # ceiling division
        t = authored + steps_before * step
    else:
        t = authored
    times = []
    while t <= as_of:
        times.append(t)
        t += step
    return times


def simulate_order(order, as_of, window_hours, seed, stats):
    """Return the administration rows for one order."""
    rng = random.Random(f"{seed}:{order['request_id']}")
    due_times = schedule_for(order, as_of, window_hours)
    scenario = pick(rng, SCENARIOS)[0]

    if scenario == "never_given":
        given = []
    elif scenario == "overdue":
        missed = min(rng.randint(1, 3), len(due_times) - 1)
        if missed < 1:
            # Only one dose was due in the window; it can't be "overdue by
            # 1 to 3 doses" and still have a dose given. Count it as all given.
            scenario = "all_given"
            stats["note:overdue_downgraded_one_dose_window"] += 1
            given = due_times
        else:
            given = due_times[:-missed]
    else:
        given = due_times
    stats["orders:" + scenario] += 1

    rows = []
    for n, due in enumerate(given, start=1):
        _, _, (low, high) = pick(rng, BANDS)
        minutes_off = rng.randint(low, high)
        if n == 1 and due == datetime.fromisoformat(order["authored_on"]):
            minutes_off = abs(minutes_off)   # no dose before the order existed
        given_at = due + timedelta(minutes=minutes_off)
        if given_at > as_of:
            # Due before "now" but would be given after it: not given yet.
            stats["doses:not_yet_given_at_as_of"] += 1
            continue
        flag = timeliness(minutes_off)
        stats["doses:" + flag] += 1
        rows.append((f"sim-{order['request_id']}-{n:03d}", order["patient_id"],
                     order["request_id"], order["med_code"], order["med_display"],
                     iso(given_at), "simulated", iso(due), flag))
    return rows


def simulate(conn, as_of=DEFAULT_AS_OF, window_hours=WINDOW_HOURS, seed=SEED):
    """Add simulated doses to medication_admin. Runs inside the ETL's transaction."""
    as_of_dt = datetime.fromisoformat(as_of)
    conn.execute("INSERT INTO simulation_setting VALUES (?, ?, ?)",
                 (iso(as_of_dt), window_hours, seed))

    cur = conn.execute(ELIGIBLE_ORDERS.read_text(encoding="utf-8"))
    columns = [d[0] for d in cur.description]
    orders = [dict(zip(columns, row)) for row in cur.fetchall()]

    stats = Counter()
    for order in orders:
        rows = simulate_order(order, as_of_dt, window_hours, seed, stats)
        conn.executemany(
            "INSERT INTO medication_admin VALUES (?,?,?,?,?,?,?,?,?)", rows)
    stats["orders:total"] = len(orders)
    return stats
