"""F5 SQL console. Story 2.3 (query log tab) and story 2.4 (query tab)."""

import sqlite3

import pandas as pd
import streamlit as st

import query_runner
from state import DB_PATH, query_log

EXAMPLE = "SELECT name, birth_date, sex\nFROM patient\nWHERE deceased = 0\nLIMIT 20"


def render():
    st.title("SQL console")
    log_tab, query_tab = st.tabs(["Query log", "Query"])
    with query_tab:   # run the query tab first so a new query shows in the log right away
        render_query_tab()
    with log_tab:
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
        if e.error:
            label = f"{e.ran_at}  ·  {e.name}  ·  FAILED  ·  {e.ms} ms"
        else:
            label = f"{e.ran_at}  ·  {e.name}  ·  {len(e.rows):,} rows  ·  {e.ms} ms"
        if e.truncated:
            label += "  ·  capped"
        with st.expander(label, expanded=(i == 0)):
            if e.error:
                st.error(f"SQLite says: {e.error}")
            st.code(e.sql.strip(), language="sql")
            if e.params:
                st.caption("Parameters: " + ", ".join(f":{k} = {v!r}" for k, v in e.params.items()))


def render_query_tab():
    """Story 2.4: read-only ad hoc SQL with a 1,000-row cap."""
    st.caption(f"Read-only. SELECT or WITH only, one statement, first "
               f"{query_runner.ROW_CAP:,} rows shown.")
    sql = st.text_area("SQL", value=st.session_state.get("console_sql", EXAMPLE),
                       height=180, key="console_sql")
    if st.button("Run", type="primary"):
        st.session_state.console_result = None
        st.session_state.console_error = None
        try:
            st.session_state.console_result = query_runner.run_console(DB_PATH, sql, query_log())
        except query_runner.RefusedQuery as exc:
            st.session_state.console_error = ("refused", str(exc))
        except (sqlite3.Error, FileNotFoundError) as exc:
            st.session_state.console_error = ("error", f"SQLite error: {exc}")

    error = st.session_state.get("console_error")
    result = st.session_state.get("console_result")
    if error:
        kind, message = error
        (st.warning if kind == "refused" else st.error)(message)
    elif result:
        note = f"{len(result.rows):,} rows in {result.ms} ms"
        if result.truncated:
            note += f". Capped: only the first {query_runner.ROW_CAP:,} rows are shown"
        st.caption(note)
        st.dataframe(pd.DataFrame(result.rows, columns=result.columns),
                     use_container_width=True, hide_index=True)
