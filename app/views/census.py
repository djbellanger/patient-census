"""Story 3.1: F1 census view. The query is sql/census.sql."""

import streamlit as st

from state import settings, show_query


def render():
    st.title("Census")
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
