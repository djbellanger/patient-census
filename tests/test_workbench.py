"""Tests for the practice system and its tickets (story 9.1)."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import calls  # noqa: E402
import onboarding  # noqa: E402
import workbench as wb  # noqa: E402


@pytest.fixture
def account(tmp_path, monkeypatch):
    monkeypatch.setattr(onboarding, "WORK_DIR", tmp_path / "my_work")
    monkeypatch.setattr(onboarding, "PUBLISH_DIR", tmp_path / "docs")
    return onboarding.register("Ana Ruiz", "ana@example.com", "practice-pass", "practice-pass")


@pytest.fixture
def state(account):
    return wb.load(account)


def at(state, id):
    return [f["id"] for f in state["build"]].index(id)


def change(state, id, **new):
    state["build"][at(state, id)].update(new)


def fix_fever(state):
    change(state, "temp", low=90, high=110)


def fix_pain(state):
    wb.put(state, None, "Pain score", "number", "", 0, 10, "", False)


def fix_layout(state):
    change(state, "comments", required=False)
    while at(state, "o2_device") != at(state, "spo2") + 1:
        wb.move(state, at(state, "o2_device"), -1)


def fix_device(state):
    wb.put(state, at(state, "o2_device"), "Oxygen device", "choice", "", None, None,
           "Room air\nNasal cannula\nMask", False)


SOLUTIONS = {"INC-2001": fix_fever, "WO-2002": fix_pain, "WO-2003": fix_layout, "INC-2004": fix_device}


def paperwork(state):
    work = wb.record(state, state["active"])
    work["tests"] = [{"level": level, "step": "s", "expected": "e", "refused": level == "Unit", "result": "Pass"}
                     for level in wb.TEST_LEVELS]
    work["request"] = {part: "A full sentence goes here." for part in wb.REQUEST_PARTS}


def finish(state, ticket_id):
    wb.take(state, ticket_id)
    SOLUTIONS[ticket_id](state)
    wb.move_to_test(state)
    paperwork(state)
    assert wb.submit(state), wb.record(state, ticket_id)["feedback"]
    wb.go_live(state)
    wb.close(state, "Found the cause and fixed it.")


def test_every_ticket_can_be_solved_in_order_and_published(account, state):
    for ticket in wb.TICKETS:
        assert wb.waiting_ticket(state) is ticket
        finish(state, ticket.id)
    assert wb.waiting_ticket(state) is None
    wb.save(account, state)
    assert len(wb.waiting_to_publish()) == 4
    text = wb.publish(account, state, "INC-2001").read_text(encoding="utf-8")
    assert "Changed Temperature" in text and "ana@example.com" not in text
    assert len(wb.waiting_to_publish()) == 3


@pytest.mark.parametrize("ticket", wb.TICKETS, ids=lambda t: t.id)
def test_every_ticket_starts_unsolved_with_a_known_caller(ticket):
    form = wb.starting_form()
    assert ticket.check(form, form)
    assert ticket.caller in calls.PEOPLE


def attempt(state, ticket_id, build):
    wb.take(state, ticket_id)
    build(state)
    wb.move_to_test(state)
    paperwork(state)
    assert not wb.submit(state)
    return " ".join(wb.record(state, ticket_id)["feedback"])


def test_limits_that_are_too_wide_are_sent_back(state):
    assert "typo" in attempt(state, "INC-2001", lambda s: change(s, "temp", low=None, high=None))


def test_doing_what_was_asked_instead_of_what_was_needed_is_sent_back(state):
    assert "sedated" in attempt(
        state, "WO-2002", lambda s: wb.put(s, None, "Pain score", "number", "", 0, 10, "", True))


def test_replacing_a_field_breaks_the_report(state):
    def rebuild(s):
        wb.remove(s, at(s, "o2_device"))
        wb.put(s, None, "Oxygen device", "choice", "", None, None, "Room air\nNasal cannula\nMask", False)
    assert "Oxygen use report went blank" in attempt(state, "INC-2004", rebuild)


def test_scope_creep_is_sent_back(state):
    def extra(s):
        fix_fever(s)
        change(s, "hr", high=300)
    assert "isn't part of this ticket" in attempt(state, "INC-2001", extra)


def test_moving_other_fields_is_sent_back(state):
    def shuffle(s):
        fix_fever(s)
        wb.move(s, 0, 1)
    assert "other fields moved" in attempt(state, "INC-2001", shuffle)


def test_nothing_goes_live_without_approval(state):
    wb.take(state, "INC-2001")
    fix_fever(state)
    with pytest.raises(onboarding.OnboardingError):
        wb.go_live(state)
    wb.move_to_test(state)
    with pytest.raises(onboarding.OnboardingError, match="Not ready"):
        wb.submit(state)
    assert state["live"] == wb.starting_form()


def test_a_new_build_makes_old_results_out_of_date(state):
    wb.take(state, "INC-2001")
    fix_fever(state)
    wb.move_to_test(state)
    paperwork(state)
    wb.move_to_test(state)
    assert {t["result"] for t in wb.record(state, "INC-2001")["tests"]} == {"Not run"}


def test_rollback_restores_the_version_before(state):
    wb.take(state, "INC-2001")
    fix_fever(state)
    wb.move_to_test(state)
    paperwork(state)
    wb.submit(state)
    wb.go_live(state)
    wb.roll_back(state)
    assert state["live"] == wb.starting_form()
    assert wb.record(state, "INC-2001")["stage"] == wb.BUILD


@pytest.mark.parametrize("value, files", [("98.6", False), ("37", True), ("abc", False), ("nan", False), ("", False)])
def test_the_starting_flowsheet_really_has_the_fault(value, files):
    temp = wb.starting_form()[:1]
    assert (wb.file_problems(temp, {"temp": value}) == []) is files


def test_a_field_keeps_its_id_when_edited(state):
    fix_device(state)
    assert "o2_device" in wb.by_id(state["build"])
