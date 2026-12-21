"""Session state shared by every page: the query log and the database path.

Streamlit reruns the whole page script on every click. To keep the query
log honest (one entry per query that actually hit the database, not one
per rerun), named query results are cached for this browser session and
reused until the parameters change, the .sql file is saved, or the ETL
reloads the database.
"""

import os
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

import query_runner

DB_PATH = Path(os.environ.get("CENSUS_DB", query_runner.ROOT / "data" / "census.db"))


def query_log():
    if "query_log" not in st.session_state:
        st.session_state.query_log = query_runner.QueryLog()
    return st.session_state.query_log


def run_named(name, params=None):
    """Run sql/<name>.sql, logging it only when it actually runs."""
    cache = st.session_state.setdefault("named_cache", {})
    db_version = DB_PATH.stat().st_mtime if DB_PATH.exists() else None
    sql_file = query_runner.SQL_DIR / f"{name}.sql"
    sql_version = sql_file.stat().st_mtime_ns if sql_file.exists() else None
    # Saving an edit to the .sql file changes sql_version, so the page
    # runs the new query instead of showing the cached result.
    key = (name, tuple(sorted((params or {}).items())), db_version, sql_version)
    if key not in cache:
        try:
            cache[key] = query_runner.run_named(DB_PATH, name, query_log(), params)
        except sqlite3.Error as exc:
            # Cache the failure too, so a broken query is logged once per
            # save, not once per click.
            cache[key] = exc
    if isinstance(cache[key], Exception):
        raise cache[key]
    return cache[key]


def settings():
    """as_of and window_hours from the simulated MAR, via sql/app_settings.sql."""
    result = run_named("app_settings")
    return dict(zip(result.columns, result.rows[0]))


def count_rows(name, params=None):
    """Row count of sql/<name>.sql for a summary tile (story 6.2).

    Uses the same cached run as the query's own page, so the count always
    matches that page and isn't logged twice. Returns a number, or a short
    status: "not written" for a stub, "error" for a failing query.
    """
    try:
        return len(run_named(name, params).rows)
    except query_runner.StubQuery:
        return "not written"
    except sqlite3.Error:
        return "error"


# Story 6.4: plain-language headers for page tables. The SQL column names
# stay exactly as the stubs specify; only the label on screen changes.
HEADERS = {
    "patient_id": "Patient ID",
    "active_condition_count": "Active conditions",
    "last_encounter_date": "Last encounter",
    "frequency_hours": "Frequency (hours)",
    "last_given": "Last given",
    "hours_overdue": "Hours overdue",
    "measured_at": "Measured at",
    "low": "Low limit",
    "high": "High limit",
}


def header(column):
    """hours_overdue -> Hours overdue, unless HEADERS says otherwise."""
    return HEADERS.get(column, column.replace("_", " ").capitalize())


def show_query(name, params=None, style=None, legend=None):
    """Run sql/<name>.sql for a page and render the outcome.

    style: optional function that takes a DataFrame and returns a pandas
    Styler (story 6.3 color bands). legend: a caption explaining the colors.

    Returns the QueryResult, or None when the query is a stub or failed.
    A stub shows "not written yet"; a SQL mistake shows SQLite's message,
    so the author can fix it.
    """
    try:
        result = run_named(name, params)
    except query_runner.StubQuery:
        st.info(f"Not written yet: sql/{name}.sql is a stub. Its header comment "
                "describes the requirement and the expected columns.")
        return None
    except sqlite3.Error as exc:
        st.error(f"sql/{name}.sql failed. SQLite says: {exc}")
        return None
    st.caption(f"{len(result.rows):,} rows in {result.ms} ms  ·  sql/{name}.sql  ·  "
               "full query in the SQL console's query log")
    frame = pd.DataFrame(result.rows, columns=result.columns)
    if legend:
        st.caption(legend)
    st.dataframe(style(frame) if style else frame,
                 use_container_width=True, hide_index=True,
                 column_config={c: st.column_config.Column(header(c)) for c in frame.columns})
    return result
