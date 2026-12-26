"""Story 9.1: Build workspace. One ticket, from the call to the closing note."""

import streamlit as st

import branding
import messages
import onboarding
import workbench as wb
from views.onboarding import welcome


def render():
    account = st.session_state.get("account")
    if not account:
        welcome()
        return
    try:
        state = wb.load(account)
        for text in st.session_state.pop("ob:errors", []):
            st.error(text)
        if state["active"]:
            work_ticket(account, state)
        else:
            nothing_open(account, state)
    except onboarding.OnboardingError as exc:
        st.error(str(exc))


def act(account, action, *details):
    """Button callback: change the saved state, or show why it was refused."""
    state = wb.load(account)
    try:
        action(state, *details)
        wb.save(account, state)
    except onboarding.OnboardingError as exc:
        st.session_state["ob:errors"] = [str(exc)]


def nothing_open(account, state):
    st.title("Build workspace")
    st.write("No ticket is open. Accept one on My shift. This is what the nurses are using right now:")
    nurse_view(state["live"], "live")
    done = [t for t in wb.TICKETS if wb.record(state, t.id)["stage"] == wb.DONE]
    if done:
        st.subheader("Closed tickets")
    for t in done:
        with st.expander(f"{t.id}: {t.title}"):
            st.code(wb.write_up(account, t.id, wb.record(state, t.id)), language="markdown", wrap_lines=True)
            if st.button("Publish this ticket", key=f"publish_{t.id}", type="primary"):
                path = wb.publish(account, state, t.id).relative_to(onboarding.ROOT).as_posix()
                st.success(f"Copied to {path}. Nothing is on GitHub yet. When you're ready:")
                st.code(f'git add {path}\ngit commit -m "Practice ticket {t.id}"\ngit push', language="bash")


def work_ticket(account, state):
    ticket = wb.BY_ID[state["active"]]
    work = wb.record(state, ticket.id)
    stage = work["stage"]
    st.html(branding.steps(wb.STAGES, stage))
    st.html(branding.ticket_card(f"{ticket.id}: {ticket.title}", wb.STAGES[stage], ticket.caller, ticket.says))
    st.caption(f"{ticket.kind}, {ticket.priority.lower()} priority. Respond within {ticket.respond}.")
    if work["feedback"]:
        st.warning("**Sent back by the change board**\n\n" + "\n".join(f"- {f}" for f in work["feedback"])
                   + "\n\nGo back to Build, fix it, and test it again.")
    if stage == wb.BUILD:
        ask_box(account, ticket, work)
        builder(account, state)
    elif stage == wb.TEST:
        tester(account, state, work)
    elif stage == wb.APPROVED:
        st.success("Renee: Approved. You can move it to Live.")
        changes(state)
        st.button("Move to Live", type="primary", on_click=act, args=(account, wb.go_live))
    else:
        live_check(account, state)
    with st.expander("Work log"):
        for when, text in work["log"]:
            st.markdown(f"`{when}` {text}")


def ask(account, ticket, n):
    act(account, wb.ask, ticket.id, n)
    question, answer = ticket.questions[n]
    messages.add(account, ticket.caller, question, mine=True, about=ticket.id, key=f"{ticket.id} question {n}")
    messages.add(account, ticket.caller, answer, about=ticket.id, key=f"{ticket.id} answer {n}")


def submit(account, ticket):
    act(account, wb.submit)
    work = wb.record(wb.load(account), ticket.id)
    if work["stage"] == wb.APPROVED:
        reply = "Approved. You can move it to Live."
    elif work["feedback"]:
        reply = "Sent back. " + " ".join(work["feedback"])
    else:
        return
    messages.add(account, "Renee", f"Here's my change request. {work['request']['change'].strip()}",
                 mine=True, about=ticket.id)
    messages.add(account, "Renee", reply, about=ticket.id)


def ask_box(account, ticket, work):
    st.subheader(f"Ask {ticket.caller}")
    for n, (question, answer) in enumerate(ticket.questions):
        if n in work["asked"]:
            st.markdown(f"**You:** {question}  \n**{ticket.caller}:** {answer}")
        else:
            st.button(question, key=f"ask_{ticket.id}_{n}", icon=":material/chat:", on_click=ask,
                      args=(account, ticket, n))


# ---- Build -----------------------------------------------------------------

def builder(account, state):
    st.subheader("Build")
    st.caption(f"You're changing the Build copy of {wb.FORM}. Nurses can't see it.")
    blocks, preview = st.columns([3, 2], gap="large")
    with blocks:
        form = state["build"]
        for n, f in enumerate(form):
            with st.container(border=True):
                text, up, down, edit = st.columns([6, 1, 1, 2], vertical_alignment="center")
                text.markdown(f"**{f['label']}**  \n{wb.describe(f)}")
                up.button("", icon=":material/arrow_upward:", key=f"up_{f['id']}", disabled=n == 0,
                          help=f"Move {f['label']} up", on_click=act, args=(account, wb.move, n, -1))
                down.button("", icon=":material/arrow_downward:", key=f"down_{f['id']}",
                            disabled=n == len(form) - 1, help=f"Move {f['label']} down", on_click=act,
                            args=(account, wb.move, n, 1))
                with edit.popover("Edit", width="stretch"):
                    edit_form(account, f, n)
        with st.popover("Add a field", icon=":material/add:"):
            edit_form(account, wb.field("new", "", "number", required=False), None)
    with preview:
        st.markdown("**What a nurse would see**")
        nurse_view(state["build"], "build")
    changes(state, "build")
    st.button("Move to Test", type="primary", on_click=act, args=(account, wb.move_to_test))


def edit_form(account, f, position):
    key = f"edit_{f['id']}"
    kind = st.selectbox("Type", list(wb.KINDS), index=list(wb.KINDS).index(f["kind"]),
                        format_func=wb.KINDS.get, key=f"{key}_kind")
    with st.form(key, border=False):
        label = st.text_input("Name", f["label"])
        unit, low, high, choices = "", None, None, ""
        if kind == "number":
            unit = st.text_input("Unit", f["unit"])
            low = st.number_input("Lowest allowed", value=None if f["low"] is None else float(f["low"]), format="%g")
            high = st.number_input("Highest allowed", value=None if f["high"] is None else float(f["high"]), format="%g")
        elif kind == "choice":
            choices = st.text_area("Choices, one per line", "\n".join(f["choices"]))
        required = st.checkbox("Required", f["required"])
        if position is not None:
            st.caption(f"Field ID: {f['id']}. Used by: {', '.join(wb.REPORTS.get(f['id'], ['no reports']))}.")
        if st.form_submit_button("Save", type="primary"):
            act(account, wb.put, position, label, kind, unit, low, high, choices, required)
            st.rerun()
    if position is not None:
        st.button("Remove this field", key=f"{key}_remove", icon=":material/delete:", on_click=act,
                  args=(account, wb.remove, position))


def nurse_view(form, where):
    """The flowsheet as a working form, so a build can be tried, not only read."""
    with st.form(f"nurse_{where}"):
        st.markdown(f"**{wb.FORM}**  \nTest patient: Zztest, Juniper")
        entries = {}
        for f in form:
            label = f["label"] + (f" ({f['unit']})" if f["unit"] else "") + (" *" if f["required"] else "")
            key = f"{where}_{f['id']}_{f['kind']}"
            entries[f["id"]] = (st.selectbox(label, f["choices"], index=None, key=key) if f["kind"] == "choice"
                                else st.text_input(label, key=key))
        if st.form_submit_button("File"):
            problems = wb.file_problems(form, entries)
            if problems:
                st.error("Not filed.\n\n" + "\n".join(f"- {p}" for p in problems))
            else:
                st.success("Filed.")
        st.caption("\\* Required")


def changes(state, where="test"):
    lines = wb.differences(state["live"], state[where])
    st.markdown("**Different from Live:**" if lines else "Nothing is different from Live yet.")
    if lines:
        st.markdown("\n".join(f"- {line}" for line in lines))


# ---- Test and change request -----------------------------------------------

def tester(account, state, work):
    left, right = st.columns([2, 3], gap="large")
    with left:
        st.subheader("Try it in Test")
        nurse_view(state["test"], "test")
        with st.expander("Reports that read this flowsheet"):
            now = {f["id"] for f in state["test"]}
            for f in state["live"]:
                for report in wb.REPORTS.get(f["id"], []):
                    st.markdown(f"- {report}, {f['label']}: {'has data' if f['id'] in now else '**blank**'}")
    with right:
        st.subheader("Test script")
        for level, meaning in wb.TEST_LEVELS.items():
            st.caption(f"**{level}:** {meaning}")
        for n, case in enumerate(work["tests"]):
            with st.container(border=True):
                text, result, drop = st.columns([5, 3, 1], vertical_alignment="center")
                text.markdown(f"**{case['level']}:** {case['step']}  \nExpected: {case['expected']}")
                options = ["Not run", "Pass", "Fail"]
                key = f"ob:result_{state['active']}_{n}"
                st.session_state[key] = case["result"]
                result.selectbox("Result", options, key=key, label_visibility="collapsed",
                                 on_change=set_result, args=(account, n, key))
                drop.button("", icon=":material/delete:", key=f"drop_{n}", help="Remove this test",
                            on_click=act, args=(account, drop_test, n))
        with st.form("add_test", clear_on_submit=True):
            level = st.selectbox("Level", list(wb.TEST_LEVELS))
            step = st.text_input("What you do")
            expected = st.text_input("What should happen")
            refused = st.checkbox("This test proves bad input is refused")
            if st.form_submit_button("Add this test") and step.strip() and expected.strip():
                act(account, add_test, level, step.strip(), expected.strip(), refused)
                st.rerun()
    st.subheader("Change request")
    changes(state)
    for part, question in wb.REQUEST_PARTS.items():
        key = f"ob:request_{state['active']}_{part}"
        st.session_state.setdefault(key, work["request"].get(part, ""))
        st.text_area(question, key=key, on_change=set_request, args=(account, part, key))
    gaps = wb.missing_from_request(work)
    if gaps:
        st.info("**Before you can submit**\n\n" + "\n".join(f"- {g}" for g in gaps))
    send, back = st.columns(2)
    send.button("Submit to the change board", type="primary", width="stretch", disabled=bool(gaps),
                on_click=submit, args=(account, wb.BY_ID[state["active"]]))
    back.button("Back to Build", width="stretch", on_click=act, args=(account, wb.back_to_build))


def add_test(state, level, step, expected, refused):
    wb.record(state, state["active"])["tests"].append(
        {"level": level, "step": step, "expected": expected, "refused": refused, "result": "Not run"})


def drop_test(state, n):
    wb.record(state, state["active"])["tests"].pop(n)


def set_result(account, n, key):
    value = st.session_state[key]
    act(account, lambda state: wb.record(state, state["active"])["tests"][n].update(result=value))


def set_request(account, part, key):
    value = st.session_state[key]
    act(account, lambda state: wb.record(state, state["active"])["request"].update({part: value}))


def live_check(account, state):
    st.subheader("Check it in Live")
    st.write("Real staff are using your change now. Try it one more time, then close the ticket.")
    nurse_view(state["live"], "live")
    with st.form("close"):
        note = st.text_area("Closing note: what was wrong, and what you did")
        if st.form_submit_button("Close the ticket", type="primary"):
            act(account, wb.close, note)
            st.rerun()
    st.button("Something's wrong. Roll it back.", icon=":material/undo:", on_click=act, args=(account, wb.roll_back))
