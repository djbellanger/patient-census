"""Tests for the onboarding calls (story 7.6)."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import calls  # noqa: E402
import onboarding  # noqa: E402


def test_every_task_has_one_call_and_none_are_left_over():
    assert set(calls.calls()) == {i for d in onboarding.days() for i in onboarding.task_ids(d)}


def test_every_caller_has_a_portrait_and_a_role():
    assert {name for name, _ in calls.calls().values()} <= set(calls.PEOPLE)


@pytest.mark.parametrize("name", calls.PEOPLE)
def test_portraits_are_drawn_not_loaded(name):
    assert calls.portrait(name).startswith("data:image/svg+xml;base64,")


def test_calls_never_contain_sql():
    text = " ".join(line for _, line in calls.calls().values())
    assert not any(word in text for word in ("SELECT", "JOIN", "GROUP BY", "ROW_NUMBER", "julianday"))
