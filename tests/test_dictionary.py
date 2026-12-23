"""Tests for the data dictionary (story 4.3)."""

import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import dictionary  # noqa: E402


def schema():
    """{table: {columns}} as SQLite builds them from the schema files."""
    conn = sqlite3.connect(":memory:")
    for name in ("schema.sql", "config_schema.sql"):
        conn.executescript((ROOT / "etl" / name).read_text(encoding="utf-8"))
    tables = [t for (t,) in conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")]
    return {t: {row[1] for row in conn.execute(f"PRAGMA table_info({t})")} for t in tables}


def test_every_table_is_covered_and_none_are_invented():
    _, sections = dictionary.load()
    assert set(sections) == set(schema())


@pytest.mark.parametrize("table", sorted(schema()))
def test_every_column_is_covered_and_none_are_invented(table):
    _, sections = dictionary.load()
    assert set(dictionary.columns(sections[table])) == schema()[table]


@pytest.mark.parametrize("table", sorted(schema()))
def test_every_table_states_its_grain_repeats_and_gotchas(table):
    _, sections = dictionary.load()
    for label in ("**One row is:** ", "**Same patient twice?** ", "**Gotchas**\n\n- "):
        assert label in sections[table], f"{table} is missing {label.strip()}"


def test_a_column_with_no_meaning_does_not_count():
    assert dictionary.columns("| `sex` |  |\n| `name` | Full name. |") == {"name": "Full name."}
