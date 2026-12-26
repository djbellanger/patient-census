"""Tests for the SQL library (stories 8.1 and 8.2)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import library  # noqa: E402

QUERY = "SELECT name\nFROM patient\nWHERE deceased = 0"


def save(folder, title="Living patients", ask="Who is alive?", pattern="WHERE filter",
         sql=QUERY, **kw):
    return library.save(title, ask, pattern, sql, folder=folder, **kw)


def test_save_writes_the_seven_line_header_and_reads_it_back(tmp_path):
    entry = save(tmp_path, gotchas="deceased is 0/1, not a date", dialect="Same in Oracle and SQL Server")
    text = (tmp_path / "living_patients.sql").read_text(encoding="utf-8")
    header, body = text.split("\n\n", 1)
    assert [line.split(":")[0] for line in header.splitlines()] == [
        "-- Title", "-- Ask", "-- Pattern", "-- Gotchas", "-- Dialect", "-- Author", "-- Date"]
    assert "-- Author:   Dennis Bellanger" in header
    assert body.strip() == QUERY
    [again] = library.entries(tmp_path)
    assert (again.title, again.ask, again.pattern, again.gotchas, again.dialect, again.sql) == (
        "Living patients", "Who is alive?", "WHERE filter", "deceased is 0/1, not a date",
        "Same in Oracle and SQL Server", QUERY)
    assert entry == again


def test_multi_line_fields_round_trip(tmp_path):
    entry = save(tmp_path, gotchas="first trap\nsecond trap", dialect="Oracle: x\nSQL Server: y")
    assert entry.gotchas == "first trap\nsecond trap"
    assert entry.dialect == "Oracle: x\nSQL Server: y"
    assert entry.sql == QUERY


def test_blank_gotchas_and_dialect(tmp_path):
    entry = save(tmp_path)
    assert entry.gotchas == "None noted."
    assert entry.dialect == ""
    assert library.status(entry) == "Dialect to review"


@pytest.mark.parametrize("title, ask, pattern, sql, message", [
    ("", "ask", "p", QUERY, "Title"),
    ("   ", "ask", "p", QUERY, "Title"),
    ("T", "", "p", QUERY, "Ask"),
    ("T", "ask", "", QUERY, "Pattern"),
    ("T", "ask", "p", "DELETE FROM patient", "starts with DELETE"),
    ("T", "ask", "p", "", "Type a query"),
])
def test_save_refuses_bad_input(tmp_path, title, ask, pattern, sql, message):
    with pytest.raises(library.LibraryError, match=message):
        library.save(title, ask, pattern, sql, folder=tmp_path)
    assert library.entries(tmp_path) == []


def test_save_wont_overwrite_unless_told(tmp_path):
    save(tmp_path, title="Counts", sql="SELECT 1")
    with pytest.raises(library.LibraryError, match="already exists"):
        save(tmp_path, title="counts", sql="SELECT 2")
    save(tmp_path, title="Counts", sql="SELECT 2", replace=True)
    [entry] = library.entries(tmp_path)
    assert entry.sql == "SELECT 2"


def test_search_covers_every_field(tmp_path):
    save(tmp_path, title="Duplicate check", ask="Same name and birth date", pattern="GROUP BY, HAVING",
         sql="SELECT name, birth_date FROM patient", gotchas="COUNT inside WHERE")
    save(tmp_path, title="Vitals count", ask="Readings per vital", pattern="aggregate",
         sql="SELECT loinc_code FROM observation", dialect="LISTAGG in Oracle")
    found = lambda text: [e.title for e in library.entries(tmp_path) if e.matches(text)]
    assert found("duplicate") == ["Duplicate check"]       # title
    assert found("READINGS") == ["Vitals count"]           # ask, any case
    assert found("having") == ["Duplicate check"]          # pattern
    assert found("inside where") == ["Duplicate check"]    # gotchas
    assert found("listagg") == ["Vitals count"]            # dialect
    assert found("observation") == ["Vitals count"]        # SQL
    assert len(found("")) == 2


def test_hand_written_file_without_header_still_appears(tmp_path):
    (tmp_path / "my_scratch_query.sql").write_text("-- just a note\nSELECT 1\n", encoding="utf-8")
    [entry] = library.entries(tmp_path)
    assert (entry.title, entry.ask, entry.sql) == ("my scratch query", "", "-- just a note\nSELECT 1")


def test_file_with_header_but_no_sql_yet(tmp_path):
    (tmp_path / "draft.sql").write_text("-- Title:    Draft\n-- Ask:      Something\n"
                                        "-- Pattern:  anti-join\n\n-- SQL to add\n", encoding="utf-8")
    [entry] = library.entries(tmp_path)
    assert entry.title == "Draft" and not entry.has_sql
    assert "SQL to add" in library.status(entry)


def test_delete_removes_the_file_and_updates_the_index(tmp_path):
    folder = tmp_path / "library"
    entry = save(folder, title="Temp")
    assert "Temp" in (tmp_path / "LIBRARY.md").read_text(encoding="utf-8")
    library.delete(entry.slug, folder=folder)
    assert library.entries(folder) == []
    assert "Temp" not in (tmp_path / "LIBRARY.md").read_text(encoding="utf-8")
    with pytest.raises(library.LibraryError):
        library.delete(entry.slug, folder=folder)


def test_index_lists_every_script_and_groups_by_pattern(tmp_path):
    folder = tmp_path / "library"
    save(folder, title="No allergy (LEFT JOIN)", ask="Who has no allergy?", pattern="anti-join, LEFT JOIN / IS NULL")
    save(folder, title="No allergy (NOT EXISTS)", ask="Who has no allergy?", pattern="Anti-join; NOT EXISTS")
    save(folder, title="Pipes | in title", ask="a", pattern="GROUP BY")
    text = (tmp_path / "LIBRARY.md").read_text(encoding="utf-8")
    table, by_pattern = text.split("## By pattern")
    assert table.count("](library/") == 3
    assert "Pipes \\| in title" in table                    # a | can't break the table
    anti = by_pattern.split("### anti-join")[1].split("###")[0]
    assert "No allergy (LEFT JOIN)" in anti and "No allergy (NOT EXISTS)" in anti   # any case groups together
    assert by_pattern.count("### ") == 4                     # anti-join, GROUP BY, LEFT JOIN / IS NULL, NOT EXISTS
    assert library.index_is_current(folder)


def test_entries_sorted_by_title_and_missing_folder_is_empty(tmp_path):
    for n in ["beta", "Alpha", "gamma"]:
        save(tmp_path, title=n, sql="SELECT 1")
    assert [e.title for e in library.entries(tmp_path)] == ["Alpha", "beta", "gamma"]
    assert library.entries(tmp_path / "nope") == []


def test_library_survives_reset_and_reload_because_it_is_files():
    # The library lives outside data/, which resets and reloads rebuild.
    assert "data" not in library.LIBRARY_DIR.parts[-3:]
    assert library.LIBRARY_DIR.parts[-2:] == ("sql", "library")


def test_real_library_headers_are_complete_and_index_is_current():
    """Story 8.2: every script in sql/library/ has the full header, and
    sql/LIBRARY.md matches the files. If this fails after a hand edit,
    run: python scripts/library_index.py"""
    for e in library.entries():
        missing = [f for f in ("ask", "pattern", "author", "date") if not getattr(e, f)]
        assert not missing, f"{e.slug}.sql is missing: {', '.join(missing)}"
    assert library.index_is_current(), "sql/LIBRARY.md is out of date: run python scripts/library_index.py"


def test_update_changes_sql_and_gotchas_and_keeps_the_rest(tmp_path):
    path = tmp_path / "1003_x.sql"
    path.write_text("-- Title:    #1003 X\n-- Ask:      How many?\n-- Pattern:  CASE, GROUP BY\n"
                    "-- Gotchas:\n-- Dialect:  line one\n--           line two\n"
                    "-- Author:   Someone Else\n-- Date:     2026-12-21\n\n-- SQL to add: write it below.\n",
                    encoding="utf-8")
    index = tmp_path / "LIBRARY.md"
    entry = library.update("1003_x", "SELECT 1", "Trap one\nTrap two", folder=tmp_path, index=index)
    assert (entry.title, entry.ask, entry.pattern) == ("#1003 X", "How many?", "CASE, GROUP BY")
    assert (entry.dialect, entry.author) == ("line one\nline two", "Someone Else")
    assert (entry.sql, entry.gotchas) == ("SELECT 1", "Trap one\nTrap two")
    assert library.index_is_current(tmp_path, index)


def test_update_refuses_empty_or_writing_sql_and_leaves_the_file_alone(tmp_path):
    index = tmp_path / "LIBRARY.md"
    entry = library.save("T", "ask", "p", "SELECT 1", folder=tmp_path, index=index)
    before = (tmp_path / "t.sql").read_bytes()
    for bad in ("", "DELETE FROM patient"):
        with pytest.raises(library.LibraryError):
            library.update(entry.slug, bad, "", folder=tmp_path, index=index)
    assert (tmp_path / "t.sql").read_bytes() == before
