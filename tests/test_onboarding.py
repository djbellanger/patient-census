"""Tests for the Onboarding page's accounts and answers (story 7.5)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import onboarding  # noqa: E402

PASSWORD = "practice-pass"


@pytest.fixture(autouse=True)
def folders(tmp_path, monkeypatch):
    monkeypatch.setattr(onboarding, "WORK_DIR", tmp_path / "my_work")
    monkeypatch.setattr(onboarding, "PUBLISH_DIR", tmp_path / "docs")


@pytest.fixture
def ana():
    return onboarding.register("Ana Ruiz", "Ana@Example.com", PASSWORD, PASSWORD)


def test_nine_days_with_unique_ids():
    days = onboarding.days()
    ids = [i for d in days for i in onboarding.task_ids(d) + onboarding.answer_ids(d)]
    assert [d["day"] for d in days] == list(range(1, 10))
    assert len(ids) == len(set(ids))


def test_sign_in_ignores_email_case(ana):
    assert onboarding.sign_in(" ANA@example.com ", PASSWORD)["id"] == ana["id"]


@pytest.mark.parametrize("email, password", [("ana@example.com", "wrong-password"),
                                             ("nobody@example.com", PASSWORD),
                                             ("ana@example.com", "")])
def test_wrong_details_are_refused_with_one_message(ana, email, password):
    with pytest.raises(onboarding.OnboardingError, match="don't match an account"):
        onboarding.sign_in(email, password)


@pytest.mark.parametrize("name, email, password, confirm", [
    ("", "a@b.co", PASSWORD, PASSWORD), ("A", "not-an-email", PASSWORD, PASSWORD),
    ("A", "a@b.co", "short", "short"), ("A", "a@b.co", PASSWORD, PASSWORD + "x")])
def test_bad_registrations_are_refused(name, email, password, confirm):
    with pytest.raises(onboarding.OnboardingError):
        onboarding.register(name, email, password, confirm)
    assert onboarding.accounts() == []


def test_an_email_registers_once(ana):
    with pytest.raises(onboarding.OnboardingError, match="already registered"):
        onboarding.register("Someone", "ana@example.com", PASSWORD, PASSWORD)


def test_the_password_is_never_stored(ana):
    assert PASSWORD not in (onboarding.WORK_DIR / "accounts.json").read_text(encoding="utf-8")


def test_a_forgotten_password_keeps_the_answers(ana):
    onboarding.save(ana, "t_ask", "kept")
    onboarding.forget_password("ana@example.com")
    with pytest.raises(onboarding.OnboardingError):
        onboarding.sign_in("ana@example.com", "")
    again = onboarding.register("Ana Ruiz", "ana@example.com", "brand-new-pass", "brand-new-pass")
    assert onboarding.load(again) == {"t_ask": "kept"}


def test_a_new_account_starts_blank_and_cant_see_others(ana):
    onboarding.save(ana, "t_ask", "mine")
    other = onboarding.register("Ana Ruiz", "other@example.com", PASSWORD, PASSWORD)
    assert onboarding.load(other) == {}
    assert other["folder"] != ana["folder"]


def test_a_damaged_file_is_never_overwritten(ana):
    onboarding.save(ana, "t_ask", "x")
    path = onboarding.WORK_DIR / ana["id"] / "answers.json"
    path.write_text("{broken", encoding="utf-8")
    with pytest.raises(onboarding.OnboardingError):
        onboarding.save(ana, "t_ask", "y")
    assert path.read_text(encoding="utf-8") == "{broken"


def test_nothing_is_published_until_asked_and_never_the_email(ana):
    day = onboarding.days()[1]
    onboarding.save(ana, "t_ask", "Living patients\nby age group")
    onboarding.save(ana, "t_sql", "SELECT 1;")
    assert not onboarding.PUBLISH_DIR.exists()
    text = onboarding.publish(ana, day).read_text(encoding="utf-8")
    assert "> Living patients\n> by age group" in text
    assert "```sql\nSELECT 1;\n```" in text
    assert "ana@example.com" not in text.lower()


def test_clock_out_list_follows_a_day_through_publishing(ana):
    day = onboarding.days()[1]
    assert onboarding.waiting_to_publish() == []
    for task in onboarding.task_ids(day):
        onboarding.save(ana, task, True)
    assert onboarding.waiting_to_publish() == ["Ana Ruiz, Day 2: finished, not published"]
    onboarding.publish(ana, day)
    assert onboarding.waiting_to_publish() == []
    onboarding.save(ana, "t_ask", "an edit")
    assert "changed since you published" in onboarding.waiting_to_publish()[0]


def test_backup_and_restore(ana):
    onboarding.save(ana, "t_ask", "café")
    onboarding.save(ana, "d2a", True)
    copy = onboarding.backup(ana)
    other = onboarding.register("B", "b@example.com", PASSWORD, PASSWORD)
    onboarding.save(other, "t_sql", "left alone")
    assert onboarding.restore(other, copy) == 2
    assert onboarding.load(other) == {"t_sql": "left alone", "t_ask": "café", "d2a": True}


@pytest.mark.parametrize("text", ["not json", "[]", '{"unknown": "x"}', json.dumps({"d2a": "yes"})])
def test_restore_refuses_other_files(ana, text):
    with pytest.raises(onboarding.OnboardingError):
        onboarding.restore(ana, text)


def test_git_ignores_private_answers():
    result = subprocess.run(["git", "check-ignore", "-q", "my_work/accounts.json"], cwd=ROOT)
    assert result.returncode == 0
