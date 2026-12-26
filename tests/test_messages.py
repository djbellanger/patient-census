"""Tests for the message history (story 9.2)."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import messages  # noqa: E402
import onboarding  # noqa: E402


@pytest.fixture
def account(tmp_path, monkeypatch):
    monkeypatch.setattr(onboarding, "WORK_DIR", tmp_path)
    return {"id": "a"}


def test_a_call_is_saved_once(account):
    for _ in range(3):
        messages.add(account, "Kelly", "Hi", key="INC-2001")
    assert len(messages.load(account)) == 1
    assert messages.answered(account, "INC-2001") and not messages.answered(account, "WO-2002")


def test_search_and_threads(account):
    messages.add(account, "Kelly", "The temperature box", about="INC-2001")
    messages.add(account, "Priya", "The oxygen report", about="INC-2004")
    messages.add(account, "Kelly", "Which unit?", mine=True, about="INC-2001")
    history = messages.load(account)
    assert messages.people(history) == ["Kelly", "Priya"]
    assert len(messages.search(history, "inc-2001")) == 2
    assert len(messages.search(history, "oxygen", "Kelly")) == 0
    assert len(messages.search(history, "")) == 3
