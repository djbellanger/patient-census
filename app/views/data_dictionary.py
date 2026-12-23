"""Story 4.3: the Data dictionary page. Shows docs/DATA_DICTIONARY.md."""

import streamlit as st

import dictionary

ALL = "All tables"


def render():
    st.title("Data dictionary")
    intro, sections = dictionary.load()
    choice = st.selectbox("Jump to a table", [ALL, *sections])
    if choice == ALL:
        st.markdown(intro)
    for name, body in sections.items():
        if choice in (ALL, name):
            st.header(name, divider="gray")
            st.markdown(body)
