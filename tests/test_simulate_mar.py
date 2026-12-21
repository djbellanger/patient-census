"""Tests for the simulated MAR rules (story 1.5)."""

import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "etl"))
import simulate_mar as sim  # noqa: E402

AS_OF = datetime.fromisoformat("2026-12-21T12:00:00+00:00")


def order(authored, hours, request_id="r1"):
    return {"request_id": request_id, "patient_id": "p1", "med_code": "1",
            "med_display": "Test med", "authored_on": authored, "frequency_hours": hours}


@pytest.mark.parametrize("minutes, flag", [
    (0, "within_30"), (30, "within_30"), (-30, "within_30"),
    (31, "within_60"), (60, "within_60"), (61, "late"), (180, "late"),
])
def test_timeliness_bands(minutes, flag):
    assert sim.timeliness(minutes) == flag


def test_schedule_follows_the_orders_own_rhythm():
    # Started long ago at 03:15, every 6 hours: due at 03:15, 09:15, 15:15, 21:15.
    times = sim.schedule_for(order("2026-01-01T03:15:00+00:00", 6), AS_OF, 72)
    assert times[0] == datetime.fromisoformat("2026-12-18T15:15:00+00:00")
    assert times[-1] == datetime.fromisoformat("2026-12-21T09:15:00+00:00")
    assert all(b - a == timedelta(hours=6) for a, b in zip(times, times[1:]))
    assert len(times) == 12


def test_schedule_starts_at_the_order_when_it_began_inside_the_window():
    times = sim.schedule_for(order("2026-12-20T08:00:00+00:00", 24), AS_OF, 72)
    assert times == [datetime.fromisoformat("2026-12-20T08:00:00+00:00"),
                     datetime.fromisoformat("2026-12-21T08:00:00+00:00")]


def test_same_seed_same_doses():
    o = order("2026-01-01T03:15:00+00:00", 6)
    first = sim.simulate_order(o, AS_OF, 72, 42, Counter())
    again = sim.simulate_order(o, AS_OF, 72, 42, Counter())
    assert first == again


def test_simulated_rows_are_complete_and_never_after_as_of():
    stats = Counter()
    rows = []
    for i in range(200):
        rows += sim.simulate_order(order("2026-01-01T03:15:00+00:00", 6, f"r{i}"),
                                   AS_OF, 72, 42, stats)
    assert rows
    for (admin_id, patient_id, request_id, code, display,
         given_at, source, scheduled_at, flag) in rows:
        assert source == "simulated" and request_id and scheduled_at
        assert given_at <= sim.iso(AS_OF)
        minutes = (datetime.fromisoformat(given_at)
                   - datetime.fromisoformat(scheduled_at)).total_seconds() / 60
        assert sim.timeliness(minutes) == flag
    # All three scenarios show up across 200 orders.
    assert stats["orders:all_given"] and stats["orders:overdue"] and stats["orders:never_given"]
