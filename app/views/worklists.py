"""Stories 3.2 to 3.4: F2 to F4 worklists. Each query is a file in sql/."""

import streamlit as st

from state import settings, show_query

GRACE_MINUTES = 60   # README F2: overdue once more than 60 minutes past due


def overdue_params():
    s = settings()
    return {"as_of": s["as_of"], "grace_minutes": GRACE_MINUTES,
            "window_hours": s["window_hours"]}


def as_of_params():
    return {"as_of": settings()["as_of"]}


# name: (sql file, one-line description, function returning the parameters)
WORKLISTS = {
    "Overdue medications": (
        "worklist_overdue_meds",
        "Active scheduled medications more than 60 minutes past due, most overdue first.",
        overdue_params),
    "No allergy record": (
        "worklist_no_allergy",
        "Living patients with no allergy entry at all. On the chart, this can't be "
        "told apart from \"never asked.\"",
        as_of_params),
    "Abnormal recent vitals": (
        "worklist_abnormal_vitals",
        "Each adult patient's latest vitals outside the ranges in vital_threshold.",
        as_of_params),
}


def render():
    st.title("Worklists")
    choice = st.radio("Worklist", list(WORKLISTS), horizontal=True)
    sql_name, description, params = WORKLISTS[choice]
    st.caption(description)
    if choice == "Overdue medications":
        st.caption(f"As of {settings()['as_of']} (the fixed \"now\" of the simulated MAR).")
    show_query(sql_name, params())
