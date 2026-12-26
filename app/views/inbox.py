"""Story 9.2: the Messages page. A history to look back through."""

import streamlit as st

import calls
import messages
import onboarding
from views.onboarding import welcome

EVERYONE = "Everyone"


def render():
    account = st.session_state.get("account")
    if not account:
        welcome()
        return
    st.title("Messages")
    try:
        history = messages.load(account)
    except onboarding.OnboardingError as exc:
        st.error(str(exc))
        return
    if not history:
        st.info("No messages yet. Answer a call on My shift and the conversation is saved here.")
        return
    who, find = st.columns(2)
    person = who.selectbox("Conversation with", [EVERYONE, *messages.people(history)],
                           format_func=lambda n: n if n == EVERYONE else f"{n}, {calls.PEOPLE[n].role}")
    words = find.text_input("Search", placeholder="A ticket number or a word, like INC-2001 or oxygen")
    found = messages.search(history, words, None if person == EVERYONE else person)
    st.caption(f"{len(found)} of {len(history)} messages, oldest first")
    day = None
    for m in found:
        date, time = m["when"].split()
        if date != day:
            day = date
            st.markdown(f"**{date}**")
        with st.chat_message(m["person"], avatar=":material/badge:" if m["mine"] else calls.portrait(m["person"])):
            to = f"You to {m['person']}" if m["mine"] else m["person"]
            st.caption(f"{to}, {time}" + (f", {m['about']}" if m["about"] else ""))
            st.text(m["text"])
