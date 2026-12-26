"""Story 9.1: the practice system an analyst supports, and its tickets.

The system is one flowsheet, "Adult vital signs", kept in three copies:

    build   where changes are made
    test    where they are tested
    live    what the nurses use

A ticket moves through STAGES. Work moves one way, build to test to live,
and nothing reaches live without tests and an approved change request.
Each account has its own copy in my_work/<account id>/workbench.json.

The stages follow the duties in public analyst job postings: resolve
incidents and work orders, build, run unit, application and integrated
test scripts, document, plan communication, and support users. This is a
teaching model. It is not Epic, and its limits are not clinical guidance.

This module has no Streamlit code in it, so it can be tested on its own.
"""

import copy
import uuid
from dataclasses import dataclass
from datetime import datetime

import onboarding
from onboarding import OnboardingError

FORM = "Adult vital signs"
STAGES = ["New", "Investigate and build", "Test", "Approved", "Live check", "Resolved"]
NEW, BUILD, TEST, APPROVED, LIVE, DONE = range(6)
KINDS = {"number": "Number", "choice": "Pick from a list", "text": "Typed text"}
TEST_LEVELS = {"Unit": "The one field you changed works by itself.",
               "Application": "The whole flowsheet still works around it.",
               "Integrated": "Things that use this flowsheet, such as reports, still work."}
REQUEST_PARTS = {"change": "What is changing, and why?", "risk": "What could go wrong, and for whom?",
                 "rollback": "How do we undo it?", "message": "What will you tell the staff who use it?"}
# Which reports read which fields, by the field's permanent ID.
REPORTS = {"temp": ["Quality vitals report"], "spo2": ["Quality vitals report", "Oxygen use report"],
           "o2_device": ["Oxygen use report"], "hr": ["Quality vitals report"]}


def field(id, label, kind, unit="", low=None, high=None, choices=(), required=True):
    return {"id": id, "label": label, "kind": kind, "unit": unit, "low": low, "high": high,
            "choices": list(choices), "required": required}


def starting_form():
    return [field("temp", "Temperature", "number", "°F", 30, 43),
            field("hr", "Heart rate", "number", "beats per minute", 20, 250),
            field("resp", "Respiratory rate", "number", "breaths per minute", 4, 60),
            field("sbp", "Systolic blood pressure", "number", "mmHg", 50, 260),
            field("spo2", "Oxygen saturation", "number", "%", 50, 100),
            field("position", "Patient position", "choice", choices=["Lying", "Sitting", "Standing"],
                  required=False),
            field("comments", "Comments", "text"),
            field("o2_device", "Oxygen device", "text", required=False)]


# ---- The flowsheet, as a nurse uses it -------------------------------------

def file_problems(form, entries):
    """Why the flowsheet won't file, one line per problem. Empty means it files."""
    problems = []
    for f in form:
        value = str(entries.get(f["id"]) or "").strip()
        if not value:
            if f["required"]:
                problems.append(f"{f['label']} is required.")
            continue
        if f["kind"] == "number":
            try:
                number = float(value)
            except ValueError:
                problems.append(f"{f['label']} must be a number.")
                continue
            low, high = f["low"], f["high"]
            if not number == number or (low is not None and number < low) or (high is not None and number > high):
                limits = (f"between {low:g} and {high:g}" if low is not None and high is not None
                          else f"at least {low:g}" if low is not None else f"no more than {high:g}"
                          if high is not None else "a real number")
                problems.append(f"{f['label']} must be {limits}.")
        elif f["kind"] == "choice" and value not in f["choices"]:
            problems.append(f"{f['label']} must be one of the listed choices.")
    return problems


def accepts(f, value):
    return not file_problems([f], {f["id"]: value})


# ---- Tickets ---------------------------------------------------------------

@dataclass(frozen=True)
class Ticket:
    id: str
    kind: str              # Incident or Work order
    priority: str
    respond: str
    caller: str
    title: str
    says: str
    questions: tuple       # (question, answer)
    scope: tuple           # field ids this ticket may change
    check: object          # function(live form, test form) -> what the requester still sees wrong


def by_id(form):
    return {f["id"]: f for f in form}


def check_fever(live, test):
    f = by_id(test).get("temp")
    if not f:
        return []          # the reports check speaks up about a missing field
    if not all(accepts(f, v) for v in ("90", "98.6", "101.3", "110")):
        return ["I tried a few real temperatures and it still turned some of them away."]
    if accepts(f, "37") or accepts(f, "1013"):
        return ["It takes my fever now, but it also let me file an obvious typo."]
    return [] if f["unit"] == "°F" else ["The unit next to the box changed. We chart in Fahrenheit."]


def check_pain(live, test):
    old = by_id(live)
    new = [f for f in test if f["id"] not in old and "pain" in f["label"].lower()]
    if not new:
        return ["I don't see a pain score on the flowsheet."]
    f = new[0]
    if f["kind"] != "number" or not (accepts(f, "0") and accepts(f, "10")) or accepts(f, "11") or accepts(f, "-1"):
        return ["The pain score doesn't match the scale we use."]
    return ["My nurse with a sedated patient couldn't file the flowsheet."] if f["required"] else []


def check_layout(live, test):
    ids = [f["id"] for f in test]
    if "spo2" not in ids or "o2_device" not in ids or "comments" not in ids:
        return []
    problems = []
    if ids.index("o2_device") != ids.index("spo2") + 1:
        problems.append("My nurses still have to hunt for the oxygen device.")
    if by_id(test)["comments"]["required"]:
        problems.append("They still can't file without typing something in the comments.")
    return problems


def check_device(live, test):
    f = by_id(test).get("o2_device")
    if not f:
        return []
    wanted = {"room air", "nasal cannula", "mask"}
    if f["kind"] != "choice":
        return ["People can still type it any way they like."]
    return [] if {c.strip().lower() for c in f["choices"]} == wanted else ["The list doesn't match the answers I need."]


TICKETS = (
    Ticket("INC-2001", "Incident", "High", "15 minutes", "Kelly", "Can't chart a fever",
           "It's Kelly on med-surg. My patient is running 101.3 and the temperature box won't take it. "
           "I'm on paper for now, but I can't keep that up.",
           (("Is it just this patient, or everyone?",
             "Everyone. My last three patients had the same problem, and another unit is seeing it too."),
            ("What did you type, and what did it say?",
             "I typed 101.3. It said it must be between 30 and 43. We chart in Fahrenheit, so that makes no sense."),
            ("What's the lowest and highest you'd ever need to chart?",
             "Anything from 90 to 110 covers us. Past that it's a typo, and I'd want it stopped.")),
           ("temp",), check_fever),
    Ticket("WO-2002", "Work order", "Normal", "2 business days", "Priya", "Add a pain score",
           "Hi, it's Priya in Nursing Informatics. I need a pain score on the vital signs flowsheet, and I'd like "
           "it required for every patient. Can you add it?",
           (("What problem would this solve?",
             "Right now pain gets typed into the comments, so I can't report on it."),
            ("Which scale do you use?", "Zero to ten."),
            ("Can every patient give you a number?",
             "Oh. Good point. Sedated patients can't. If it's required, their nurse couldn't file anything. "
             "Let's leave it optional.")),
           (), check_pain),
    Ticket("WO-2003", "Work order", "Normal", "2 business days", "Dana", "The flowsheet takes too long",
           "It's Dana. My nurses say the vitals flowsheet slows them down. The oxygen device is way at the bottom, "
           "and they can't file without typing a comment. Can you clean that up?",
           (("Where should the oxygen device go?",
             "Right after oxygen saturation. They check the two together."),
            ("Does anyone rely on the comment being required?",
             "No. People type a period just to get past it."),
            ("Should anything else move?", "Please don't. They know the rest by heart.")),
           ("comments",), check_layout),
    Ticket("INC-2004", "Incident", "Medium", "4 hours", "Priya", "The oxygen report is a mess",
           "Priya again. My oxygen report has \"RA\", \"room air\" and \"r/a\" as three different things. They're all "
           "the same. Can you fix it at the source?",
           (("Which answers do you need?", "Room air, nasal cannula, or mask."),
            ("Could I build a new field and delete the old one?",
             "Please don't. My report reads the field that's there now. Last time someone did that, it went blank."),
            ("What about entries that are already charted?",
             "Leave those alone. I'll sort them out on my side.")),
           ("o2_device",), check_device),
)
BY_ID = {t.id: t for t in TICKETS}


# ---- Saved state -----------------------------------------------------------

def _path(account):
    return onboarding.WORK_DIR / account["id"] / "workbench.json"


def load(account):
    form = starting_form()
    return onboarding.read_file(_path(account), {
        "build": form, "test": copy.deepcopy(form), "live": copy.deepcopy(form),
        "previous": [], "active": None, "tickets": {}})


def save(account, state):
    onboarding.write_file(_path(account), state)


def record(state, ticket_id):
    """One ticket's saved work, created on first use."""
    return state["tickets"].setdefault(ticket_id, {
        "stage": NEW, "asked": [], "tests": [], "request": {}, "log": [], "feedback": [], "before": None})


def log(state, ticket_id, text):
    record(state, ticket_id)["log"].append([datetime.now().strftime("%Y-%m-%d %H:%M"), text])




def waiting_ticket(state):
    """The next ticket to call about, or None while one is being worked."""
    if state["active"]:
        return None
    return next((t for t in TICKETS if record(state, t.id)["stage"] == NEW), None)


# ---- Moving a ticket along -------------------------------------------------

def take(state, ticket_id):
    if state["active"]:
        raise OnboardingError(f"Finish {state['active']} first.")
    work = record(state, ticket_id)
    work.update(stage=BUILD, before=copy.deepcopy(state["live"]))
    # Start from what the nurses have now, so old experiments don't ride along.
    state["build"], state["test"] = copy.deepcopy(state["live"]), copy.deepcopy(state["live"])
    state["active"] = ticket_id
    log(state, ticket_id, "Accepted the ticket")


def ask(state, ticket_id, number):
    work = record(state, ticket_id)
    if number not in work["asked"]:
        work["asked"].append(number)
        log(state, ticket_id, f"Asked: {BY_ID[ticket_id].questions[number][0]}")


def move_to_test(state):
    ticket_id = state["active"]
    if state["build"] == state["live"]:
        raise OnboardingError("Build matches Live, so there's nothing to test yet.")
    state["test"] = copy.deepcopy(state["build"])
    work = record(state, ticket_id)
    work["stage"], work["feedback"] = TEST, []
    for case in work["tests"]:
        case["result"] = "Not run"       # new build, so every result is out of date
    log(state, ticket_id, "Moved the build to Test")


def back_to_build(state):
    record(state, state["active"])["stage"] = BUILD
    log(state, state["active"], "Went back to Build")


def missing_from_request(work):
    """What the change board needs before it will look at a request."""
    tests, gaps = work["tests"], []
    for level in TEST_LEVELS:
        if not any(t["level"] == level for t in tests):
            gaps.append(f"There is no {level.lower()} test in the test script.")
    if tests and not any(t["refused"] for t in tests):
        gaps.append("No test proves that bad input is refused.")
    if any(t["result"] != "Pass" for t in tests):
        gaps.append("Every test must be run and passed on this build.")
    for part, question in REQUEST_PARTS.items():
        if len(work["request"].get(part, "").strip()) < 15:
            gaps.append(f"Not answered yet: {question}")
    return gaps


def review(live, test, ticket):
    """What people find when they try the build in Test. Empty means approved."""
    found = [f"{ticket.caller}: {p}" for p in ticket.check(live, test)]
    now, before = by_id(test), by_id(live)
    for id in before:
        if id not in now:
            reports = REPORTS.get(id)
            found.append(f"Reporting: the {' and '.join(reports)} went blank for {before[id]['label']} in Test."
                         if reports else f"Nursing: {before[id]['label']} is gone from the flowsheet.")
        elif id not in ticket.scope and now[id] != before[id]:
            found.append(f"Change board: {before[id]['label']} changed too, and it isn't part of this ticket.")
    new = [f["label"] for f in test if f["id"] not in before]
    if len(new) > (1 if ticket.id == "WO-2002" else 0):
        found.append(f"Change board: these fields are new and aren't part of this ticket: {', '.join(new)}.")
    moved = "o2_device" if ticket.id == "WO-2003" else None
    order = [i for i in before if i in now and i != moved]
    if [f["id"] for f in test if f["id"] in order] != order:
        found.append("Nursing: other fields moved. People know this flowsheet by heart.")
    return found


def submit(state):
    """Send the change request. Returns True when it is approved."""
    ticket = BY_ID[state["active"]]
    work = record(state, ticket.id)
    gaps = missing_from_request(work)
    if gaps:
        raise OnboardingError("Not ready to submit. " + " ".join(gaps))
    work["feedback"] = review(state["live"], state["test"], ticket)
    if work["feedback"]:
        log(state, ticket.id, "Change request sent back: " + " ".join(work["feedback"]))
        return False
    work["stage"] = APPROVED
    log(state, ticket.id, "Change request approved")
    return True


def go_live(state):
    work = record(state, state["active"])
    if work["stage"] != APPROVED:
        raise OnboardingError("Only an approved change can go live.")
    state["previous"].append(state["live"])
    state["live"] = copy.deepcopy(state["test"])
    work["stage"] = LIVE
    log(state, state["active"], "Moved the change to Live")


def roll_back(state):
    work = record(state, state["active"])
    if work["stage"] != LIVE:
        raise OnboardingError("There's nothing to roll back.")
    state["live"] = state["previous"].pop()
    work["stage"] = BUILD
    log(state, state["active"], "Rolled Live back to the version before")


def close(state, note):
    if len(note.strip()) < 15:
        raise OnboardingError("Write a closing note first: what was wrong, and what you did.")
    ticket_id = state["active"]
    work = record(state, ticket_id)
    if work["stage"] != LIVE:
        raise OnboardingError("The change has to be live before you can close the ticket.")
    work.update(stage=DONE, note=note.strip(), after=copy.deepcopy(state["live"]))
    log(state, ticket_id, "Closed the ticket")
    state["active"] = None


# ---- Editing the build -----------------------------------------------------

def move(state, position, step):
    form, target = state["build"], position + step
    if 0 <= target < len(form):
        form[position], form[target] = form[target], form[position]


def remove(state, position):
    state["build"].pop(position)


def put(state, position, label, kind, unit, low, high, choices, required):
    """Change the field at position, or add a new one when position is None."""
    label = label.strip()
    options = [c.strip() for c in choices.splitlines() if c.strip()]
    if not label:
        raise OnboardingError("The field needs a name.")
    if kind == "number" and low is not None and high is not None and low > high:
        raise OnboardingError("The lowest value is higher than the highest value.")
    if kind == "choice" and len(options) < 2:
        raise OnboardingError("A list needs at least two choices, one per line.")
    old = state["build"][position] if position is not None else None
    # A field keeps its ID for life. A new field never reuses an old one.
    new = field(old["id"] if old else "f_" + uuid.uuid4().hex[:8], label, kind, unit.strip() if kind == "number" else "",
                low if kind == "number" else None, high if kind == "number" else None,
                options if kind == "choice" else (), required)
    if old:
        state["build"][position] = new
    else:
        state["build"].append(new)


# ---- Write-ups -------------------------------------------------------------

def describe(f):
    parts = [KINDS[f["kind"]].lower()]
    if f["unit"]:
        parts.append(f["unit"])
    if f["low"] is not None or f["high"] is not None:
        parts.append(f"{'any' if f['low'] is None else format(f['low'], 'g')} to "
                     f"{'any' if f['high'] is None else format(f['high'], 'g')}")
    if f["choices"]:
        parts.append(" / ".join(f["choices"]))
    parts.append("required" if f["required"] else "optional")
    return ", ".join(parts)


def differences(before, after):
    """Plain-language list of what changed between two versions."""
    old, new, lines = by_id(before), by_id(after), []
    for f in after:
        if f["id"] not in old:
            lines.append(f"Added {f['label']} ({describe(f)})")
        elif f != old[f["id"]]:
            was = old[f["id"]]
            lines.append(f"Changed {was['label']}: {describe(was)} is now "
                         f"{f['label'] + ', ' if f['label'] != was['label'] else ''}{describe(f)}")
    lines += [f"Removed {f['label']}" for f in before if f["id"] not in new]
    a, b = [i for i in old if i in new], [i for i in new if i in old]
    if a != b:
        lines.append("New order: " + ", ".join(f["label"] for f in after))
    return lines


def published_file(account, ticket_id):
    return onboarding.PUBLISH_DIR / account["folder"] / "tickets" / f"{ticket_id}.md"


def write_up(account, ticket_id, work):
    t = BY_ID[ticket_id]
    cell = lambda text: str(text).replace("|", "\\|").replace("\n", " ")
    lines = [f"# {t.id}: {t.title}", "", f"{account['name']}, analyst practice on a made-up system.", "",
             f"**{t.kind}, {t.priority.lower()} priority.** From {t.caller}:", "", f"> {t.says}", ""]
    if work["asked"]:
        lines += ["## What I asked", ""]
        for n in work["asked"]:
            lines += [f"- **{t.questions[n][0]}** {t.questions[n][1]}"]
        lines.append("")
    lines += ["## What I changed", ""] + [f"- {d}" for d in differences(work["before"], work["after"])]
    lines += ["", "## Test script", "", "| Level | Test | Expected | Result |", "|---|---|---|---|"]
    lines += [f"| {c['level']} | {cell(c['step'])} | {cell(c['expected'])} | {c['result']} |" for c in work["tests"]]
    lines += ["", "## Change request", ""]
    for part, question in REQUEST_PARTS.items():
        lines += [f"**{question}**", "", work["request"][part].strip(), ""]
    lines += ["## Closing note", "", work["note"], "", "## Work log", ""]
    lines += [f"- {when}: {text}" for when, text in work["log"]]
    return "\n".join(lines) + "\n"


def publish(account, state, ticket_id):
    path = published_file(account, ticket_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(write_up(account, ticket_id, record(state, ticket_id)), encoding="utf-8")
    return path


def publish_waiting():
    """Publish every closed ticket that isn't in the portfolio. Returns the files written."""
    return [publish(account, load(account), t.id)
            for account in onboarding.accounts() for t in TICKETS
            if load(account)["tickets"].get(t.id, {}).get("stage") == DONE
            and not published_file(account, t.id).exists()]


def waiting_to_publish():
    """Closed tickets that aren't in the portfolio yet, for clock out."""
    return [f"{account['name']}, {t.id}: closed, not published"
            for account in onboarding.accounts() for t in TICKETS
            if load(account)["tickets"].get(t.id, {}).get("stage") == DONE
            and not published_file(account, t.id).exists()]
