"""Story 2.1: app shell with sidebar navigation.

Run from the repo root:  streamlit run app/main.py
"""

import streamlit as st

from views import census, sql_console, worklists

st.set_page_config(page_title="Patient Census", layout="wide")

pages = st.navigation([
    st.Page(census.render, title="Census", default=True),   # served at the root address
    st.Page(worklists.render, title="Worklists", url_path="worklists"),
    st.Page(sql_console.render, title="SQL console", url_path="sql-console"),
])

st.sidebar.caption("Synthetic data from Synthea. Demonstration only; not clinical guidance.")
pages.run()
