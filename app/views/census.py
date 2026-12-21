"""Story 3.1: F1 census view. The query is sql/census.sql.
Story 6.2: a summary row with the census and worklist counts."""

import streamlit as st

from state import count_rows, settings, show_query
from views.worklists import WORKLISTS

ALL_FILTERS = {"name_search": "", "min_age": 0, "max_age": 120, "sex": ""}


def summary_row():
    """One tile per query: the census and each worklist, as their pages run them."""
    tiles = [("Living patients", count_rows("census", {**ALL_FILTERS, "as_of": settings()["as_of"]}))]
    for label, (sql_name, _, params) in WORKLISTS.items():
        tiles.append((label, count_rows(sql_name, params())))
    for column, (label, value) in zip(st.columns(len(tiles)), tiles):
        if isinstance(value, int):
            column.metric(label, f"{value:,}")
        else:
            column.metric(label, "–")
            column.caption(value)


def render():
    st.title("Census")
    summary_row()
    st.divider()
    st.caption("All living patients.")

    left, middle, right = st.columns([2, 2, 1])
    name_search = left.text_input("Name contains")
    min_age, max_age = middle.slider("Age", 0, 120, (0, 120))
    sex = right.selectbox("Sex", ["All", "female", "male"])

    show_query("census", {
        "name_search": name_search.strip(),
        "min_age": min_age,
        "max_age": max_age,
        "sex": "" if sex == "All" else sex,
        "as_of": settings()["as_of"],
    })
