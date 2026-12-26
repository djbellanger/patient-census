"""Stories 7.6 and 9.1: the phone. Any page can ring it."""

import streamlit as st

import calls
import messages


def answer_call(key, name, line, about):
    st.session_state["ob:calls"][key] = "answered"
    messages.add(st.session_state["account"], name, line, about=about, key=key)


def ring(key, name, line, next_step, about=""):
    """Ring once for this key, then keep the call on the page.

    Returns True once the call has been answered.
    """
    taken = st.session_state.setdefault("ob:calls", {})       # key: "answered" or "missed"
    if key not in taken and messages.answered(st.session_state["account"], key):
        taken[key] = "answered"          # answered on an earlier shift
    st.session_state["ob:quiet"] = st.session_state.get("ob:quiet", False)
    if key not in taken and st.session_state["ob:quiet"]:
        taken[key] = "missed"
    answered = taken.get(key) == "answered"
    with st.container(border=True):
        if answered:
            st.html(calls.talking(name, line))
            st.markdown(f"**Next step:** {next_step}")
        else:
            left, right = st.columns([3, 1], vertical_alignment="center")
            left.markdown(f":material/phone_missed: **Missed call from {name}**, {calls.PEOPLE[name].role}")
            if right.button("Call back", width="stretch"):
                answer_call(key, name, line, about)
                st.rerun()
        st.toggle("Do not disturb", key="ob:quiet",
                  help="Calls stop popping up. They wait here as missed calls.")
    if key not in taken and not st.session_state.get("clocking_out"):
        incoming(key, name, line, next_step, about)
    return answered


def hang_up():
    """Closing the pop-up without answering leaves a missed call."""
    key = st.session_state.get("ob:ringing")
    if key:
        st.session_state["ob:calls"].setdefault(key, "missed")


@st.dialog("Wasatch Valley Health phone", on_dismiss=hang_up)
def incoming(key, name, line, next_step, about):
    st.session_state["ob:ringing"] = key
    if st.session_state.get("ob:talking") != key:
        st.html(calls.ringing(name))
        answer, later = st.columns(2)
        if answer.button("Answer", type="primary", icon=":material/call:", width="stretch"):
            st.session_state["ob:talking"] = key
            st.rerun(scope="fragment")
        if later.button("Call back later", icon=":material/voicemail:", width="stretch"):
            st.session_state["ob:calls"][key] = "missed"
            st.rerun()
        return
    answer_call(key, name, line, about)
    st.html(calls.talking(name, line))
    st.markdown(f"**Next step:** {next_step}")
    if st.button("I'm on it", type="primary", width="stretch"):
        st.rerun()
