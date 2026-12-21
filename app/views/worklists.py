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


# Story 6.3: color bands. Translucent tints sit on top of the theme's own
# background, so the text stays readable in light and dark. The number or
# word in the cell always carries the meaning; color only adds emphasis.
AMBER = "background-color: rgba(245, 158, 11, 0.30)"
RED = "background-color: rgba(220, 38, 38, 0.30)"
BLUE = "background-color: rgba(37, 99, 235, 0.30)"


def band_overdue(hours):
    if hours is None:
        return ""
    return RED if hours > 4 else AMBER


def band_flag(flag):
    return {"HIGH": RED, "LOW": BLUE}.get(flag, "")


def plain_number(value):
    return "None" if value is None or value != value else f"{value:g}"   # NaN != NaN


def styled(column, band):
    """Color one column if the query returned it; otherwise leave the table alone."""
    def apply(frame):
        if column not in frame.columns:
            return frame
        # Styling makes pandas print decimals with six places (12.000000);
        # show numbers as the query returned them (12, 4.1) instead.
        decimals = frame.select_dtypes("float").columns
        return (frame.style.map(band, subset=[column])
                .format({c: plain_number for c in decimals}))
    return apply


# sql file: (style function, legend)
STYLES = {
    "worklist_overdue_meds": (
        styled("hours_overdue", band_overdue),
        "Hours overdue: :orange-background[1 to 4 hours] · :red-background[more than 4 hours]"),
    "worklist_abnormal_vitals": (
        styled("flag", band_flag),
        "Flag: :red-background[HIGH] above the high limit · :blue-background[LOW] below the low limit"),
}


def render():
    st.title("Worklists")
    choice = st.radio("Worklist", list(WORKLISTS), horizontal=True)
    sql_name, description, params = WORKLISTS[choice]
    st.caption(description)
    if choice == "Overdue medications":
        st.caption(f"As of {settings()['as_of']} (the fixed \"now\" of the simulated MAR).")
    style, legend = STYLES.get(sql_name, (None, None))
    show_query(sql_name, params(), style=style, legend=legend)
