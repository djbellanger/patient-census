"""Tests for the Query tab's step-by-step builder (story 2.5)."""

import re
import sqlite3
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
from sql_helper import (OPERATORS, PIECES, as_name, as_value, insert, next_step, path,  # noqa: E402
                        tables_used)

AFTER_FROM = ["WHERE", "GROUP BY", "ORDER BY", "LIMIT", "JOIN", "LEFT JOIN"]


@pytest.mark.parametrize("sql, picker, pieces", [
    ("", "", ["SELECT"]),
    ("-- a note\n", "", ["SELECT"]),
    ("SELECT ", "column", ["*", "COUNT(*)", "CASE"]),
    ("select name", "column", ["COUNT(*)", "CASE", "AS", "FROM"]),
    ("SELECT name, ", "column", ["*", "COUNT(*)", "CASE"]),
    ("SELECT COUNT(*)", "column", ["COUNT(*)", "CASE", "AS", "FROM"]),
    ("SELECT COUNT(*) AS", "name", []),
    ("SELECT COUNT(*) AS visits", "column", ["COUNT(*)", "CASE", "FROM"]),
    ("SELECT COUNT(", "column", ["*", "SELECT"]),
    ("SELECT COUNT(DISTINCT patient_id", "", [")"]),
    ("SELECT CASE", "", ["WHEN"]),
    ("SELECT CASE WHEN", "column", []),
    ("SELECT CASE WHEN sex", "operator", []),
    ("SELECT CASE WHEN sex =", "value", []),
    ("SELECT CASE WHEN sex = 'male'", "", ["THEN", "AND", "OR"]),
    ("SELECT CASE WHEN sex = 'male' THEN", "value", []),
    ("SELECT CASE WHEN sex = 'male' THEN 'M'", "", ["WHEN", "ELSE", "END"]),
    ("SELECT CASE WHEN sex = 'male' THEN 'M' ELSE 'F'", "", ["END"]),
    ("SELECT CASE WHEN sex = 'male' THEN 'M' ELSE 'F' END", "column", ["COUNT(*)", "CASE", "AS", "FROM"]),
    ("SELECT * FROM", "table", []),
    ("SELECT * FROM patient", "", AFTER_FROM),
    ("SELECT * FROM patient p", "", AFTER_FROM),
    ("SELECT * FROM patient;", "", AFTER_FROM),
    ("SELECT * FROM patient LEFT  JOIN", "table", []),
    ("SELECT * FROM patient JOIN encounter", "", ["ON"]),
    ("SELECT * FROM patient JOIN encounter ON", "column", []),
    ("SELECT * FROM patient JOIN encounter ON a.x =", "column", []),
    ("SELECT * FROM patient WHERE", "column", []),
    ("SELECT * FROM patient WHERE sex", "operator", []),
    ("SELECT * FROM patient WHERE sex = 'from where'", "", ["AND", "OR", "GROUP BY", "ORDER BY", "LIMIT"]),
    ("SELECT * FROM patient WHERE sex IS NOT NULL", "", ["AND", "OR", "GROUP BY", "ORDER BY", "LIMIT"]),
    ("SELECT * FROM patient WHERE sex = 'male' AND", "column", []),
    ("SELECT * FROM patient WHERE n BETWEEN 1 AND", "value", []),
    ("SELECT * FROM patient WHERE n BETWEEN 1 AND 5 AND", "column", []),
    ("SELECT * FROM patient WHERE sex IN ('a', 'b')", "", ["AND", "OR", "GROUP BY", "ORDER BY", "LIMIT"]),
    ("SELECT * FROM patient WHERE NOT EXISTS (", "column", ["*", "SELECT"]),
    ("SELECT * FROM patient WHERE NOT EXISTS (SELECT 1 FROM allergy", "", AFTER_FROM + [")"]),
    ("SELECT sex FROM patient GROUP BY", "column", []),
    ("SELECT sex FROM patient GROUP BY sex", "column", ["HAVING", "ORDER BY", "LIMIT"]),
    ("SELECT sex FROM patient GROUP BY sex HAVING", "column", ["COUNT(*)"]),
    ("SELECT sex FROM patient GROUP BY sex HAVING COUNT(*)", "operator", []),
    ("SELECT sex FROM patient GROUP BY sex HAVING COUNT(*) > 5", "", ["AND", "OR", "ORDER BY", "LIMIT"]),
    ("SELECT sex FROM patient ORDER BY sex", "column", ["DESC", "LIMIT"]),
    ("SELECT sex FROM patient ORDER BY sex DESC", "column", ["LIMIT"]),
    ("SELECT sex FROM patient LIMIT", "value", []),
    ("SELECT sex FROM patient LIMIT 5", "", []),
    ("SELECT 1 UNION ALL", "", ["SELECT"]),
    ("WITH recent AS (", "column", ["*", "SELECT"]),
])
def test_next_step(sql, picker, pieces):
    step = next_step(sql)
    assert (step.picker, step.pieces) == (picker, pieces)
    assert step.prompt


@pytest.mark.parametrize("sql", ["))", "END", "( ( (", "'unfinished", "AND", ", ,", "é ~ $", "DROP TABLE x", "SELECT 'it''s"])
def test_strange_text_never_breaks_the_bar(sql):
    assert next_step(sql).prompt
    path(sql)
    insert(sql, "name", True)


@pytest.mark.parametrize("sql, piece, item, expected", [
    ("", "SELECT", False, "SELECT "),
    ("SELECT ", "name", True, "SELECT name "),
    ("SELECT name ", "sex", True, "SELECT name, sex "),
    ("SELECT name,", "sex", True, "SELECT name, sex "),
    ("SELECT * ", "sex", True, "SELECT *, sex "),
    ("SELECT COUNT(", "sex", True, "SELECT COUNT(sex "),
    ("SELECT COUNT(sex ", ")", False, "SELECT COUNT(sex) "),
    ("SELECT name", "FROM", False, "SELECT name\nFROM "),
    ("SELECT name FROM patient WHERE", "sex", True, "SELECT name FROM patient WHERE sex "),
    ("SELECT CASE WHEN", "sex", True, "SELECT CASE WHEN sex "),
    ("GROUP BY sex", "deceased", True, "GROUP BY sex, deceased "),
    ("ORDER BY sex DESC", "name", True, "ORDER BY sex DESC, name "),
    ("SELECT name;", "FROM", False, "SELECT name\nFROM "),
    ("SELECT name, -- the patient", "sex", True, "SELECT name, -- the patient\nsex "),
])
def test_insert(sql, piece, item, expected):
    assert insert(sql, piece, item) == expected


def test_every_offered_piece_explains_itself():
    for piece, (meaning, example) in PIECES.items():
        assert meaning and re.search(re.escape(piece), example), piece
    assert all(OPERATORS.values())


def test_values_and_names():
    assert [as_value(v) for v in ("5", "-1.5", "female", "O'Brien", "'done'", "2026-12-21")] == [
        "5", "-1.5", "'female'", "'O''Brien'", "'done'", "'2026-12-21'"]
    assert [as_name(v) for v in ("visits", "Total visits!", "30 day", "  ")] == [
        "visits", "total_visits", "n_30_day", ""]


def test_path_and_tables():
    sql = "SELECT a FROM patient LEFT JOIN Encounter ON x = y"
    assert path(sql) == ["SELECT", "FROM", "LEFT JOIN", "ON"]
    assert tables_used(sql, {"patient", "encounter", "allergy"}) == ["patient", "encounter"]


def console():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path.cwd() / "app"))
    from views import sql_console
    sql_console.render()


@pytest.fixture
def app(monkeypatch):
    monkeypatch.chdir(ROOT)
    return AppTest.from_function(console, default_timeout=10).run()


def box(app):
    return app.text_area(key="console_sql").value


def click(app, key):
    app.button(key=key).click().run()
    assert not app.exception


def build_keys(app):
    return {b.key[6:] for b in app.button if b.key and b.key.startswith("build_")} - {"undo", "clear", "add"}


def test_build_a_whole_query_with_the_bar_and_run_it(app):
    assert box(app) == "" and build_keys(app) == {"SELECT"}      # one choice to start with
    click(app, "build_SELECT")
    app.selectbox(key="build_table_").select("encounter").run()
    app.selectbox(key="build_column_encounter").select("class").run()
    click(app, "build_add")
    click(app, "build_COUNT(*)")
    click(app, "build_AS")
    app.text_input(key="build_name").input("Visits")
    next(b for b in app.button if b.label == "Add").click().run()
    click(app, "build_FROM")
    assert app.selectbox(key="build_from").value == "encounter"  # suggests the table just used
    click(app, "build_add")
    click(app, "build_WHERE")
    assert app.selectbox(key="build_table_encounter").options == ["encounter"]
    app.selectbox(key="build_column_encounter").select("class").run()
    click(app, "build_add")
    app.selectbox(key="build_operator").select("<>").run()
    click(app, "build_add")
    app.text_input(key="build_value").input("VR")
    next(b for b in app.button if b.label == "Add").click().run()
    click(app, "build_GROUP BY")
    app.selectbox(key="build_column_encounter").select("class").run()
    click(app, "build_add")
    assert box(app) == ("SELECT class, COUNT(*) AS visits\nFROM encounter\n"
                        "WHERE class <> 'VR'\nGROUP BY class ")
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE encounter (class TEXT)")
    conn.executemany("INSERT INTO encounter VALUES (?)", [("AMB",), ("AMB",), ("VR",)])
    assert conn.execute(box(app)).fetchall() == [("AMB", 2)]


def test_joined_tables_get_their_names_written(app):
    app.text_area(key="console_sql").input("SELECT * FROM patient JOIN encounter ON").run()
    click(app, "build_add")
    assert box(app) == "SELECT * FROM patient JOIN encounter ON patient.patient_id "


def test_undo_goes_back_step_by_step_but_never_loses_typing(app):
    click(app, "build_SELECT")
    click(app, "build_COUNT(*)")
    click(app, "build_undo")
    assert box(app) == "SELECT "
    click(app, "build_undo")
    assert box(app) == "" and app.button(key="build_undo").disabled
    app.text_area(key="console_sql").input("SELECT 1").run()
    assert app.button(key="build_undo").disabled
    click(app, "build_FROM")
    assert box(app) == "SELECT 1\nFROM "                          # typed text is kept
    click(app, "build_undo")
    assert box(app) == "SELECT 1" and app.button(key="build_undo").disabled
    click(app, "build_clear")
    click(app, "build_undo")
    assert box(app) == "SELECT 1"                                 # Clear can be taken back
