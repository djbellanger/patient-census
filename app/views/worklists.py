"""F2 to F4 worklists. Placeholders until stories 3.2 to 3.4."""

import streamlit as st

WORKLISTS = {
    "Overdue medications": "Story 3.2 (F2): active scheduled meds past their interval.",
    "No allergy record": "Story 3.3 (F3): patients with no AllergyIntolerance entry at all.",
    "Abnormal recent vitals": "Story 3.4 (F4): latest vitals flagged against vital_threshold.",
}


def render():
    st.title("Worklists")
    choice = st.radio("Worklist", list(WORKLISTS), horizontal=True)
    st.info(f"Coming in {WORKLISTS[choice]}")
