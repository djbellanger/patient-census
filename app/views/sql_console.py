"""F5 SQL console. Story 2.3 (query log tab); the query tab comes in 2.4."""

import streamlit as st

from state import query_log


def render():
    st.title("SQL console")
    render_log_tab()


def render_log_tab():
    """Story 2.3: every query the app ran this session, newest first."""
    entries = query_log().entries
    if not entries:
        st.caption("No queries yet. Every query the app runs will appear here, newest first.")
        return
    st.caption(f"{len(entries)} queries this session, newest first. "
               "The log resets when you refresh the page.")
    for i, e in enumerate(entries):
        label = f"{e.ran_at}  ·  {e.name}  ·  {len(e.rows):,} rows  ·  {e.ms} ms"
        if e.truncated:
            label += "  ·  capped"
        with st.expander(label, expanded=(i == 0)):
            st.code(e.sql.strip(), language="sql")
            if e.params:
                st.caption("Parameters: " + ", ".join(f":{k} = {v!r}" for k, v in e.params.items()))
