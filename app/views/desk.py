"""Story 9.1: My shift, the first page after clocking in."""

from datetime import datetime

import streamlit as st

import branding
import onboarding
import workbench as wb
from views import phone
from views.onboarding import sign_out, welcome


def render():
    account = st.session_state.get("account")
    if not account:
        welcome()
        return
    try:
        shift(account)
    except onboarding.OnboardingError as exc:
        st.error(str(exc))


def shift(account):
    state = wb.load(account)
    closed = sum(wb.record(state, t.id)["stage"] == wb.DONE for t in wb.TICKETS)
    now = datetime.now()
    st.html(branding.banner(f"{branding.greeting(now.hour)}, {account['name'].split()[0]}.",
                            f"You're on shift and on call. {now:%A, %B} {now.day}.",
                            f'<div class="wv-num" style="margin-top:18px">{closed} of {len(wb.TICKETS)} tickets closed</div>',
                            account["name"]))
    pages = st.session_state["pages"]
    caller = wb.waiting_ticket(state)
    if caller:
        if phone.ring(caller.id, caller.caller, caller.says, f"accept {caller.id}", caller.id) and st.button(
                f"Accept {caller.id}", type="primary", icon=":material/assignment_turned_in:"):
            wb.take(state, caller.id)
            wb.save(account, state)
            st.switch_page(pages["build"])
    elif state["active"]:
        ticket = wb.BY_ID[state["active"]]
        with st.container(border=True):
            st.markdown(f"**You're working on {ticket.id}: {ticket.title}**  \n"
                        f"Stage: {wb.STAGES[wb.record(state, ticket.id)['stage']]}")
            if st.button("Open it", type="primary"):
                st.switch_page(pages["build"])
    else:
        st.success("The queue is clear. Good time for training or a mystery drill.")

    st.subheader("Ticket queue")
    known = [t for t in wb.TICKETS if wb.record(state, t.id)["stage"] != wb.NEW or t is caller]
    st.dataframe([{"Ticket": t.id, "Type": t.kind, "Priority": t.priority, "Respond within": t.respond,
                   "From": t.caller, "Summary": t.title, "Stage": wb.STAGES[wb.record(state, t.id)["stage"]]}
                  for t in known], hide_index=True, width="stretch")

    answers, days = onboarding.load(account), onboarding.days()
    day = next((d for d in days if not onboarding.is_finished(d, answers)), None)
    left, right = st.columns([4, 1], vertical_alignment="center")
    if day:
        task = next(t for t in day["tasks"] if not answers.get(t["id"]))
        left.markdown(f"**Training, Day {day['day']}: {day['title']}.** Next: {task['title']}")
        if right.button("Go to training", width="stretch"):
            st.switch_page(pages["onboarding"])
    if st.button("Sign out"):
        sign_out()
        st.rerun()
