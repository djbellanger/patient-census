"""Tests for Handle Cleanup (story 7.8), run against throwaway git repos."""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import onboarding  # noqa: E402
import shift  # noqa: E402

PASSWORD = "practice-pass"


def git(folder, *words):
    return subprocess.run(["git", *words], cwd=folder, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    remote, work = tmp_path / "remote.git", tmp_path / "work"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(remote))
    git(tmp_path, "init", "-q", "-b", "main", str(work))
    git(work, "config", "user.name", "Test")
    git(work, "config", "user.email", "test@example.com")
    git(work, "remote", "add", "origin", str(remote))
    (work / ".gitignore").write_text("my_work/\n")
    git(work, "add", "-A")
    git(work, "commit", "-qm", "first")
    git(work, "push", "-qu", "origin", "main")
    monkeypatch.setattr(onboarding, "ROOT", work)
    monkeypatch.setattr(onboarding, "WORK_DIR", work / "my_work")
    monkeypatch.setattr(onboarding, "PUBLISH_DIR", work / "docs" / "onboarding")
    monkeypatch.setattr(shift, "_git_is_running", lambda: False)
    return work


def finish_day(account, n=0):
    for item in onboarding.task_ids(onboarding.days()[n]):
        onboarding.save(account, item, True)


def sent(repo):
    return git(repo, "ls-tree", "-r", "--name-only", "origin/main").splitlines()


def test_publishes_commits_and_pushes_but_not_private_files(repo):
    ana = onboarding.register("Ana", "ana@mail.test", PASSWORD, PASSWORD)
    finish_day(ana)
    (repo / "query.sql").write_text("SELECT 1")
    done = shift.clean_up("My shift")
    assert "Pushed to GitHub" in done and shift.handoff() == []
    assert sent(repo) == [".gitignore", "docs/onboarding/ana/day-01.md", "query.sql"]
    assert git(repo, "log", "-1", "--format=%s", "origin/main") == "My shift"


def test_sends_a_commit_that_was_never_pushed(repo):
    (repo / "a.txt").write_text("a")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "earlier")
    shift.clean_up("x")
    assert "a.txt" in sent(repo)


@pytest.mark.parametrize("name, text", [("notes.db", "x"), ("data/x.csv", "x"), ("notes.md", "mail ana@mail.test")])
def test_stops_before_committing_anything_private(repo, name, text):
    onboarding.register("Ana", "ana@mail.test", PASSWORD, PASSWORD)
    (repo / name).parent.mkdir(exist_ok=True)
    (repo / name).write_text(text)
    with pytest.raises(shift.CleanupError, match="Nothing was sent"):
        shift.clean_up("x")
    assert git(repo, "rev-list", "--count", "HEAD") == "1" and (repo / name).exists()


def test_a_stale_lock_is_cleared_but_a_live_one_is_not(repo, monkeypatch):
    lock = repo / ".git" / "index.lock"
    (repo / "a.txt").write_text("a")
    for running in (True, None):
        lock.write_text("")
        monkeypatch.setattr(shift, "_git_is_running", lambda: running)
        with pytest.raises(shift.CleanupError, match="still open"):
            shift.clean_up("x")
        assert lock.exists()
    monkeypatch.setattr(shift, "_git_is_running", lambda: False)
    shift.clean_up("x")
    assert not lock.exists() and "a.txt" in sent(repo)


def test_a_failed_push_says_the_work_is_only_here(repo):
    git(repo, "remote", "set-url", "origin", str(repo / "gone.git"))
    (repo / "a.txt").write_text("a")
    with pytest.raises(shift.CleanupError, match="not on GitHub yet"):
        shift.clean_up("x")
    assert git(repo, "log", "-1", "--format=%s") == "x"


def test_a_clash_with_github_leaves_the_local_commit_whole(repo, tmp_path):
    other = tmp_path / "other"
    git(tmp_path, "clone", "-q", str(tmp_path / "remote.git"), str(other))
    git(other, "config", "user.name", "O")
    git(other, "config", "user.email", "o@example.com")
    (other / "a.txt").write_text("theirs")
    git(other, "add", "-A")
    git(other, "commit", "-qm", "theirs")
    git(other, "push", "-q")
    (repo / "a.txt").write_text("mine")
    with pytest.raises(shift.CleanupError, match="not on GitHub yet"):
        shift.clean_up("mine")
    assert (repo / "a.txt").read_text() == "mine" and git(repo, "status", "--short") == ""


def test_rename_moves_published_pages_and_keeps_private_edits_private(repo):
    ana = onboarding.register("Ana", "ana@mail.test", PASSWORD, PASSWORD)
    day = onboarding.days()[0]
    finish_day(ana)
    onboarding.publish(ana, day)
    ticket = onboarding.PUBLISH_DIR / "ana" / "tickets" / "INC-1.md"
    ticket.parent.mkdir()
    ticket.write_text("# INC-1\n\nAna, analyst practice on a made-up system.\n", encoding="utf-8")
    new = onboarding.rename(ana["id"], "Ana Ruiz")
    folder = onboarding.PUBLISH_DIR / "ana-ruiz"
    assert new["folder"] == "ana-ruiz" and not (onboarding.PUBLISH_DIR / "ana").exists()
    assert "Ana Ruiz, analyst" in (folder / "tickets" / "INC-1.md").read_text(encoding="utf-8")
    assert onboarding.publish_status(new, day, onboarding.load(new)) == "published"
    assert onboarding.sign_in("ana@mail.test", PASSWORD)["name"] == "Ana Ruiz"
