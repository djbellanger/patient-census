"""Story 2.1: app shell with sidebar navigation.

Run from the repo root:  streamlit run app/main.py
"""

import streamlit as st

import branding
from views import build, census, clock_out, data_dictionary, desk, inbox, onboarding, sql_console, worklists

st.set_page_config(page_title=f"Patient Census | {branding.HOSPITAL}", page_icon=str(branding.MARK),
                   layout="wide")
st.logo(str(branding.LOGO), size="large", icon_image=str(branding.MARK))

build_page = st.Page(build.render, title="Build workspace", icon=":material/build:", url_path="build")
onboarding_page = st.Page(onboarding.render, title="Onboarding", icon=":material/badge:", url_path="onboarding")
st.session_state["pages"] = {"build": build_page, "onboarding": onboarding_page}   # for buttons that jump

pages = st.navigation({
    "Today": [
        st.Page(desk.render, title="My shift", icon=":material/support_agent:", default=True),   # the root address
        build_page,
        st.Page(inbox.render, title="Messages", icon=":material/forum:", url_path="messages"),
    ],
    "Patients": [
        st.Page(census.render, title="Census", icon=":material/bed:", url_path="census"),
        st.Page(worklists.render, title="Worklists", icon=":material/checklist:", url_path="worklists"),
    ],
    "Analyst tools": [
        st.Page(sql_console.render, title="SQL console", icon=":material/terminal:", url_path="sql-console"),
        st.Page(data_dictionary.render, title="Data dictionary", icon=":material/menu_book:",
                url_path="data-dictionary"),
    ],
    "Training": [onboarding_page],
})

clock_out.button()

# Regular text, not a faded caption: the notice must stay readable in
# both themes (story 6.1).
st.sidebar.markdown("**Demonstration only.** Made-up hospital, synthetic data from Synthea; "
                    "not clinical guidance.")
st.sidebar.caption("Light or dark theme: the ⋮ menu at the top right (System, Light, or Dark).")
pages.run()
