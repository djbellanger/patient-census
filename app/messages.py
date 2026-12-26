"""Story 9.2: the message history. Every call, question, and reply, by person.

Saved per account in my_work/<account id>/messages.json, which git ignores.
A message with a key is saved once, however many times the page reruns.

This module has no Streamlit code in it, so it can be tested on its own.
"""

from datetime import datetime

import onboarding


def _path(account):
    return onboarding.WORK_DIR / account["id"] / "messages.json"


def load(account):
    """Oldest first: [{when, person, mine, text, about, key}]"""
    return onboarding.read_file(_path(account), [])


def add(account, person, text, mine=False, about="", key=None):
    history = load(account)
    if key and any(m["key"] == key for m in history):
        return
    history.append({"when": datetime.now().strftime("%Y-%m-%d %H:%M"), "person": person,
                    "mine": mine, "text": text, "about": about, "key": key})
    onboarding.write_file(_path(account), history)


def answered(account, key):
    return any(m["key"] == key for m in load(account))


def people(history):
    """Names, most recent conversation first."""
    return list(dict.fromkeys(m["person"] for m in reversed(history)))


def search(history, words, person=None):
    """Messages that contain every word, in the text, the ticket, or the name."""
    wanted = words.lower().split()
    return [m for m in history if (person is None or m["person"] == person)
            and all(w in f"{m['person']} {m['about']} {m['text']}".lower() for w in wanted)]
