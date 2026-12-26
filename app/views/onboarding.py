"""Story 7.5: the Onboarding page. Sign in, work the checklist, publish a day."""

from datetime import datetime

import streamlit as st

import branding
import calls
import onboarding
from views import phone

SAVED = ":material/lock: Your answers save on this computer as you go. Only a day you publish can reach GitHub."
STATUS = {"private": "Private. Not published.",
          "published": "Published. Commit it to send it to GitHub.",
          "changed": "You've changed this day since you published it. Publish again to update it."}


def render():
    try:
        account = st.session_state.get("account")
        if account:
            checklist(account)
        else:
            welcome()
    except onboarding.OnboardingError as exc:
        st.error(str(exc))


def welcome():
    st.html(branding.banner("Welcome to Clinical Applications",
                            "Your first nine days as an analyst start here. Sign in to pick up where "
                            "you left off, or create an account if you're new."))
    sign_in, register = st.tabs(["Sign in", "Create account"])
    with sign_in, st.form("sign_in", width=460):
        email = st.text_input("Email", autocomplete="email")
        password = st.text_input("Password", type="password", autocomplete="current-password")
        if st.form_submit_button("Sign in", type="primary"):
            enter(onboarding.sign_in, email, password)
    with register, st.form("register", width=460):
        name = st.text_input("Name", help="Shown on any day you publish.")
        email = st.text_input("Email", autocomplete="email", key="new_email",
                              help="Only used to sign in. It is never published.")
        password = st.text_input("Password", type="password", autocomplete="new-password",
                                 key="new_password",
                                 help=f"At least {onboarding.MIN_PASSWORD} characters.")
        confirm = st.text_input("Password again", type="password", autocomplete="new-password")
        if st.form_submit_button("Create account", type="primary"):
            enter(onboarding.register, name, email, password, confirm)
    st.caption("Accounts stay on this computer. The password keeps other people who use "
               "it out of your page, but it doesn't encrypt your files, so don't reuse an "
               "important one.")


def enter(action, *details):
    try:
        account = action(*details)
    except onboarding.OnboardingError as exc:
        st.error(str(exc))
        return
    st.session_state.account = {k: account[k] for k in ("id", "name", "folder")}
    st.rerun()


def sign_out():
    # Drop this person's answers from memory, not only their name.
    for key in [k for k in st.session_state if str(k).startswith("ob:")]:
        del st.session_state[key]
    del st.session_state["account"]


def checklist(account):
    days, answers = onboarding.days(), onboarding.load(account)
    tasks = [i for day in days for i in onboarding.task_ids(day)]
    done = sum(bool(answers.get(i)) for i in tasks)
    finished = {n for n, d in enumerate(days) if onboarding.is_finished(d, answers)}
    first_open = next((n for n in range(len(days)) if n not in finished), 0)
    st.session_state.setdefault("ob:day", first_open)
    # Setting it again keeps the chosen day when you visit another page and return.
    st.session_state["ob:day"] = st.session_state["ob:day"]
    number = st.session_state["ob:day"]
    today = f"You're on Day {number + 1} of {len(days)}: {days[number]['title'].lower()}."
    st.html(branding.banner(f"{branding.greeting(datetime.now().hour)}, {account['name'].split()[0]}.",
                            today, branding.progress(done, len(tasks)), account["name"]))
    st.html(branding.route([d["title"] for d in days], finished, number))
    left, right = st.columns([4, 1], vertical_alignment="bottom")
    right.button("Sign out", on_click=sign_out, width="stretch")
    left.selectbox(
        "Open a day", range(len(days)), key="ob:day",
        format_func=lambda n: f"Day {n + 1}: {days[n]['title']}"
                              + (" (done)" if n in finished else ""))
    day = days[number]
    st.header(f"Day {day['day']}: {day['title']}", divider="gray")
    card = branding.ticket(day["goal"], number in finished)
    if card:
        st.html(card)
    else:
        st.write(day["goal"])
    phone_call(day, answers)
    st.caption(SAVED)
    for task in day["tasks"]:
        show_task(account, task, answers)
    publish_box(account, day)
    backup_box(account)


def phone_call(day, answers):
    """Story 7.6: the day's next open task arrives as a call."""
    task = next((t for t in day["tasks"] if not answers.get(t["id"])), None)
    if task:
        name, line = calls.calls()[task["id"]]
        phone.ring(task["id"], name, line, task["title"], f"Day {day['day']}")


def keep(account, item):
    onboarding.save(account, item, st.session_state[f"ob:{item}"])


def show_task(account, task, answers):
    with st.container(border=True):
        field(st.checkbox, account, task["id"], f"**{task['title']}**", answers.get(task["id"], False))
        if task["detail"]:
            # Escaped, so a ":" before a word (":as_of") isn't read as an icon.
            st.markdown(task["detail"].replace(":", "\\:").replace("_", "\\_").replace("#", "\\#"))
        if task["command"]:
            sql = task["command"].startswith(("SELECT", "DELETE"))
            st.code(task["command"], language="sql" if sql else "bash")
        for answer in task["answers"]:
            field(st.text_area, account, answer["id"], answer["label"].replace("_", "\\_"),
                  answers.get(answer["id"], ""))


def field(widget, account, item, label, value):
    """A checkbox or text box that saves itself when it changes."""
    st.session_state.setdefault(f"ob:{item}", value)
    widget(label, key=f"ob:{item}", on_change=keep, args=(account, item))


def publish_box(account, day):
    answers = onboarding.load(account)
    st.subheader("Put this day in the portfolio")
    st.write(STATUS[onboarding.publish_status(account, day, answers)])
    if not onboarding.is_finished(day, answers):
        st.caption("Some tasks aren't checked yet. They'll show as unchecked if you publish now.")
    with st.expander("Preview what will be public"):
        st.code(onboarding.render_day(account, day, answers), language="markdown", wrap_lines=True)
    if st.button("Publish this day", type="primary"):
        path = onboarding.publish(account, day).relative_to(onboarding.ROOT).as_posix()
        st.session_state["ob:published"] = (day["day"], path)
        st.rerun()
    done, path = st.session_state.get("ob:published", (None, ""))
    if done == day["day"]:
        st.success(f"Copied to {path}. Nothing is on GitHub yet. When you're ready:")
        st.code(f'git add {path}\ngit commit -m "Onboarding: Day {done} write-up"\ngit push',
                language="bash")


def backup_box(account):
    with st.expander("Back up or restore my answers"):
        st.write("Unpublished answers exist only on this computer. Download a copy to keep them safe.")
        st.download_button("Download a backup", onboarding.backup(account),
                           file_name="onboarding_answers.json", mime="application/json")
        with st.form("restore", clear_on_submit=True, border=False):
            upload = st.file_uploader("Restore from a file", type="json",
                                      help="Answers in the file replace the same answers here.")
            if st.form_submit_button("Restore") and upload:
                count = onboarding.restore(account, upload.getvalue().decode("utf-8", "replace"))
                for key in [k for k in st.session_state if str(k).startswith("ob:")]:
                    del st.session_state[key]
                st.session_state["ob:restored"] = count
                st.rerun()
        if "ob:restored" in st.session_state:
            st.success(f"Restored {st.session_state.pop('ob:restored')} items.")
