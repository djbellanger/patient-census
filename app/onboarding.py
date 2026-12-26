"""Story 7.5: accounts and saved answers for the Onboarding page.

Everything a person types is private by default. It lives in my_work/,
which git ignores:

    my_work/accounts.json          name, email, scrambled password
    my_work/<account id>/answers.json

"Publish this day" copies one finished day to docs/onboarding/<name>/,
which git tracks, so it can be reviewed and committed. An email address
is never published.

Files, not database rows: resets and ETL reloads rebuild census.db, and
they must never erase anyone's answers.

The password keeps people who share this computer out of each other's
page. It is not encryption: my_work/ holds plain text that anyone with
access to these files can read.

This module has no Streamlit code in it, so it can be tested on its own.
"""

import hashlib
import hmac
import json
import os
import re
import secrets
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK_DIR = ROOT / "my_work"
PUBLISH_DIR = ROOT / "docs" / "onboarding"
DAYS_FILE = Path(__file__).with_name("onboarding_days.json")
MIN_PASSWORD = 8
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


class OnboardingError(Exception):
    """Something the page refuses. The message is shown to the user."""


# ---- The checklist ---------------------------------------------------------

def days():
    return json.loads(DAYS_FILE.read_text(encoding="utf-8"))


def task_ids(day):
    return [task["id"] for task in day["tasks"]]


def answer_ids(day):
    return [answer["id"] for task in day["tasks"] for answer in task["answers"]]


# ---- Files -----------------------------------------------------------------

def read_file(path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        # Never carry on with a blank: the next save would erase the file.
        raise OnboardingError(f"{path} can't be read, so nothing was changed. "
                              "Fix or restore that file first.") from exc


def write_file(path, data):
    """Write to a second file, then swap it in, so a crash can't leave half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(temp, path)


# ---- Accounts --------------------------------------------------------------

def accounts():
    return read_file(WORK_DIR / "accounts.json", [])


def _scramble(password, salt):
    """One-way hash (scrypt). The password itself is never stored."""
    return hashlib.scrypt(password.encode("utf-8"), salt=bytes.fromhex(salt),
                          n=2**14, r=8, p=1).hex()


def _find(everyone, email):
    email = email.strip().lower()
    return next((a for a in everyone if a["email"] == email), None)


def _folder_name(name, everyone):
    """'Dennis Bellanger' -> dennis-bellanger, made unique with a number."""
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "analyst"
    taken = {a["folder"] for a in everyone}
    folder, number = base, 2
    while folder in taken:
        folder, number = f"{base}-{number}", number + 1
    return folder


def register(name, email, password, confirm):
    """Create an account, or set a new password after forget_password()."""
    name, email = " ".join(name.split()), email.strip().lower()
    if not name:
        raise OnboardingError("Enter your name.")
    if not EMAIL.fullmatch(email):
        raise OnboardingError("Enter a full email address, like name@example.com.")
    if len(password) < MIN_PASSWORD:
        raise OnboardingError(f"Use at least {MIN_PASSWORD} characters for the password.")
    if password != confirm:
        raise OnboardingError("The two passwords don't match.")
    everyone = accounts()
    account = _find(everyone, email)
    if account and account["password"]:
        raise OnboardingError("That email is already registered. Sign in instead.")
    if not account:
        account = {"id": uuid.uuid4().hex, "name": name, "email": email,
                   "folder": _folder_name(name, everyone)}
        everyone.append(account)
    account["salt"] = secrets.token_hex(16)
    account["password"] = _scramble(password, account["salt"])
    write_file(WORK_DIR / "accounts.json", everyone)
    return account


def sign_in(email, password):
    account = _find(accounts(), email)
    # One message for both mistakes, so it never confirms who has an account.
    if (not account or not account["password"] or not hmac.compare_digest(
            _scramble(password, account["salt"]), account["password"])):
        raise OnboardingError("That email and password don't match an account.")
    return account


def forget_password(email):
    """Clear a password. Registering again with the email sets a new one."""
    everyone = accounts()
    account = _find(everyone, email)
    if not account:
        raise OnboardingError(f"No account uses {email}.")
    account["password"] = ""
    write_file(WORK_DIR / "accounts.json", everyone)


# ---- Answers ---------------------------------------------------------------

def _answers_file(account):
    return WORK_DIR / account["id"] / "answers.json"


def load(account):
    """{task or answer id: True/False or text}"""
    return read_file(_answers_file(account), {})


def save(account, item, value):
    answers = load(account)
    answers[item] = value
    write_file(_answers_file(account), answers)


def backup(account):
    return json.dumps(load(account), indent=2, ensure_ascii=False)


def restore(account, text):
    """Load a backup file. Items that aren't in the file are left alone."""
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise OnboardingError("That isn't an answers file.") from exc
    tasks = {i for day in days() for i in task_ids(day)}
    texts = {i for day in days() for i in answer_ids(day)}
    if not isinstance(data, dict):
        raise OnboardingError("That isn't an answers file.")
    good = {k: v for k, v in data.items()
            if (k in tasks and isinstance(v, bool)) or (k in texts and isinstance(v, str))}
    if not good:
        raise OnboardingError("No onboarding answers were found in that file.")
    write_file(_answers_file(account), {**load(account), **good})
    return len(good)


# ---- Publishing ------------------------------------------------------------

def is_finished(day, answers):
    return all(answers.get(i) for i in task_ids(day))


def published_file(account, day):
    return PUBLISH_DIR / account["folder"] / f"day-{day['day']:02}.md"


def _block(item, text):
    if item.endswith("_sql"):
        # The fence must be longer than any run of backticks inside it.
        longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
        fence = "`" * max(3, longest + 1)
        return f"{fence}sql\n{text}\n{fence}"
    return "\n".join(f"> {line}".rstrip() for line in text.splitlines())


def render_day(account, day, answers):
    lines = [f"# Day {day['day']}: {day['title']}", "",
             f"{account['name']}, analyst practice on synthetic data.", "", day["goal"], ""]
    for task in day["tasks"]:
        lines += [f"- [{'x' if answers.get(task['id']) else ' '}] {task['title']}"]
    for task in day["tasks"]:
        for answer in task["answers"]:
            text = (answers.get(answer["id"]) or "").strip()
            lines += ["", f"## {answer['label']}", "",
                      _block(answer["id"], text) if text else "Not answered yet."]
    return "\n".join(lines) + "\n"


def publish(account, day):
    path = published_file(account, day)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_day(account, day, load(account)), encoding="utf-8")
    return path


def publish_status(account, day, answers):
    """'private', 'published', or 'changed' (edited since it was published)."""
    path = published_file(account, day)
    if not path.exists():
        return "private"
    same = path.read_text(encoding="utf-8") == render_day(account, day, answers)
    return "published" if same else "changed"


def publish_waiting():
    """Publish every finished or changed day. Returns the files written."""
    written = []
    for account in accounts():
        answers = load(account)
        for day in days():
            status = publish_status(account, day, answers)
            if status == "changed" or (status == "private" and is_finished(day, answers)):
                written.append(publish(account, day))
    return written


def rename(account_id, name):
    """Change the name on an account and its public folder. Returns the account.

    Pages already published move to the new folder with the new name on them.
    Only the name line changes, so answers edited since stay unpublished.
    """
    name = " ".join(name.split())
    if not name:
        raise OnboardingError("Enter the name to show on your published work.")
    everyone = accounts()
    account = next(a for a in everyone if a["id"] == account_id)
    if name == account["name"]:
        return account
    old_name, old = account["name"], PUBLISH_DIR / account["folder"]
    others = [a for a in everyone if a is not account]
    new = PUBLISH_DIR / _folder_name(name, others)
    if new != old and new.exists():
        raise OnboardingError(f"{new} already exists. Choose another name.")
    if old.exists():
        for page in old.rglob("*.md"):
            text = page.read_text(encoding="utf-8")
            page.write_text(text.replace(f"\n{old_name}, analyst practice on ",
                                         f"\n{name}, analyst practice on ", 1), encoding="utf-8")
        if new != old:
            os.replace(old, new)
    account["name"], account["folder"] = name, new.name
    write_file(WORK_DIR / "accounts.json", everyone)
    return account


def waiting_to_publish():
    """One line per finished day that isn't published, for clock out."""
    lines = []
    for account in accounts():
        answers = load(account)
        for day in days():
            status = publish_status(account, day, answers)
            if status == "changed":
                lines.append(f"{account['name']}, Day {day['day']}: changed since you published it")
            elif status == "private" and is_finished(day, answers):
                lines.append(f"{account['name']}, Day {day['day']}: finished, not published")
    return lines
