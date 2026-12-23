"""Story 2.1: app shell with sidebar navigation.

Run from the repo root:  streamlit run app/main.py
"""

import streamlit as st

from views import census, data_dictionary, sql_console, worklists

st.set_page_config(page_title="Patient Census", layout="wide")

pages = st.navigation([
    st.Page(census.render, title="Census", default=True),   # served at the root address
    st.Page(worklists.render, title="Worklists", url_path="worklists"),
    st.Page(sql_console.render, title="SQL console", url_path="sql-console"),
    st.Page(data_dictionary.render, title="Data dictionary", url_path="data-dictionary"),
])

# Regular text, not a faded caption: the notice must stay readable in
# both themes (story 6.1).
st.sidebar.markdown("**Demonstration only.** Synthetic data from Synthea; "
                    "not clinical guidance.")
st.sidebar.caption("Light or dark theme: the ⋮ menu at the top right (System, Light, or Dark).")
pages.run()
