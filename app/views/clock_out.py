"""Stories 7.7 and 7.8: the Clock out button in the sidebar, and Handle Cleanup."""

from datetime import date

import streamlit as st

import onboarding
import shift


def button():
    clicked = st.sidebar.button("Clock out", icon=":material/logout:", width="stretch")
    # Only one pop-up can be open at a time, so the phone waits on this click.
    st.session_state["clocking_out"] = clicked
    if clicked:
        st.session_state.pop("cleanup_done", None)
        confirm()


def cleanup_box():
    """Story 7.8: one click to publish finished work, commit it all, and push it."""
    with st.form("cleanup", border=True):
        st.write("**Handle Cleanup** publishes your finished work, commits everything listed above, "
                 "and pushes it to GitHub. **The repo is public, so anyone can read it.**")
        names = {a["id"]: st.text_input("Name on your published work", value=a["name"], key=f"cleanup_name_{a['id']}")
                 for a in onboarding.accounts()}
        message = st.text_input("Commit message", value=f"Practice shift {date.today().isoformat()}")
        if not st.form_submit_button("Handle Cleanup", type="primary", icon=":material/cleaning_services:",
                                     width="stretch"):
            return
    try:
        with st.spinner("Cleaning up..."):
            for account_id, name in names.items():
                account = onboarding.rename(account_id, name)
                if st.session_state.get("account", {}).get("id") == account_id:
                    st.session_state["account"] = {k: account[k] for k in ("id", "name", "folder")}
            st.session_state["cleanup_done"] = shift.clean_up(message)
    except (onboarding.OnboardingError, shift.CleanupError, OSError) as exc:
        st.error(str(exc))
    else:
        st.rerun(scope="fragment")


@st.dialog("Clock out")
def confirm():
    if st.session_state.get("shift_over"):
        st.html(shift.GOODBYE, unsafe_allow_javascript=True)
        shift.stop_soon()
        st.stop()
    try:
        items = shift.handoff()
    except onboarding.OnboardingError as exc:
        items = [("Your onboarding answers couldn't be checked", str(exc))]
    if st.session_state.get("cleanup_done"):
        st.success("  \n".join(st.session_state["cleanup_done"]))
    if items:
        st.write("Before you go:")
        for heading, detail in items:
            st.markdown(f"**{heading}**")
            st.code(detail, language=None, height=150 if detail.count("\n") > 5 else "content")
        cleanup_box()
    else:
        st.write("Everything is committed and on GitHub.")
    if st.session_state.get("console_sql", "").strip():
        st.warning("There's a query in the SQL console. Save it to your library first, or it will be lost.")
    st.caption("This closes the app, clears the query log, and restores clean data. "
               "Only Handle Cleanup commits or pushes. Nothing here deletes your work.")
    leave, stay = st.columns(2)
    if leave.button("Clock out now", type="primary", width="stretch"):
        st.session_state["shift_over"] = True
        st.rerun(scope="fragment")
    if stay.button("Keep working", width="stretch"):
        st.rerun()
