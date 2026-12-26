"""Tests for the Clock out button's checks (story 7.7)."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import onboarding  # noqa: E402
import shift  # noqa: E402
import workbench  # noqa: E402


@pytest.fixture(autouse=True)
def nothing_waiting(monkeypatch):
    monkeypatch.setattr(onboarding, "waiting_to_publish", lambda: [])
    monkeypatch.setattr(workbench, "waiting_to_publish", lambda: [])


def git_says(monkeypatch, status, ahead):
    monkeypatch.setattr(shift, "_git", lambda *words: status if words[0] == "status" else ahead)


def test_nothing_to_report(monkeypatch):
    git_says(monkeypatch, "", "0")
    assert shift.handoff() == []


def test_unsent_work_is_listed(monkeypatch):
    git_says(monkeypatch, " M README.md", "2")
    monkeypatch.setattr(onboarding, "waiting_to_publish", lambda: ["Ana, Day 2: finished, not published"])
    text = str(shift.handoff())
    assert "README.md" in text and "2 commits" in text and "Ana, Day 2" in text


def test_a_git_failure_is_never_reported_as_all_clear(monkeypatch):
    git_says(monkeypatch, None, None)
    assert "couldn't check" in shift.handoff()[0][0]


def test_the_launcher_starts_the_clock_in_script_with_an_icon():
    text = (ROOT / "Wasatch Patient Census.bat").read_text(encoding="utf-8")
    assert "scripts/clock_in.sh" in text and "wasatch.ico" in text
    assert (ROOT / "assets" / "wasatch.ico").exists()
