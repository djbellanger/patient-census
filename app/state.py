"""Session state shared by every page: the query log and the database path.

Streamlit reruns the whole page script on every click. To keep the query
log honest (one entry per query that actually hit the database, not one
per rerun), named query results are cached for this browser session and
reused until the parameters change or the ETL reloads the database.
"""

import os
from pathlib import Path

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
    key = (name, tuple(sorted((params or {}).items())), db_version)
    if key not in cache:
        cache[key] = query_runner.run_named(DB_PATH, name, query_log(), params)
    return cache[key]
