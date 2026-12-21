"""Tests for the SQL library (story 8.1)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import library  # noqa: E402

QUERY = "SELECT name\nFROM patient\nWHERE deceased = 0"


def test_save_writes_a_readable_file_and_reads_it_back(tmp_path):
    entry = library.save("Living patients", "Everyone who is alive", QUERY, folder=tmp_path)
    text = (tmp_path / "living_patients.sql").read_text(encoding="utf-8")
    assert text.startswith("-- name: Living patients\n-- description: Everyone who is alive\n-- saved: ")
    assert text.rstrip().endswith(QUERY)
    [again] = library.entries(tmp_path)
    assert (again.name, again.description, again.sql) == ("Living patients", "Everyone who is alive", QUERY)
    assert entry == again


@pytest.mark.parametrize("name, description, sql, message", [
    ("", "desc", QUERY, "name"),
    ("   ", "desc", QUERY, "name"),
    ("Name", "", QUERY, "description"),
    ("Name", "desc", "DELETE FROM patient", "starts with DELETE"),
    ("Name", "desc", "", "Type a query"),
])
def test_save_refuses_bad_input(tmp_path, name, description, sql, message):
    with pytest.raises(library.LibraryError, match=message):
        library.save(name, description, sql, folder=tmp_path)
    assert library.entries(tmp_path) == []


def test_save_wont_overwrite_unless_told(tmp_path):
    library.save("Counts", "first version", "SELECT 1", folder=tmp_path)
    with pytest.raises(library.LibraryError, match="already exists"):
        library.save("counts", "second version", "SELECT 2", folder=tmp_path)
    library.save("Counts", "second version", "SELECT 2", replace=True, folder=tmp_path)
    [entry] = library.entries(tmp_path)
    assert (entry.description, entry.sql) == ("second version", "SELECT 2")


def test_multiline_description_is_kept_on_one_line(tmp_path):
    entry = library.save("X", "line one\nline two", "SELECT 1", folder=tmp_path)
    assert entry.description == "line one line two"


def test_search_covers_name_description_and_sql(tmp_path):
    library.save("Duplicate check", "Same name and birth date", "SELECT name, birth_date FROM patient",
                 folder=tmp_path)
    library.save("Vitals count", "Readings per vital", "SELECT loinc_code FROM observation",
                 folder=tmp_path)
    found = lambda text: [e.name for e in library.entries(tmp_path) if e.matches(text)]
    assert found("duplicate") == ["Duplicate check"]       # name
    assert found("READINGS") == ["Vitals count"]           # description, any case
    assert found("observation") == ["Vitals count"]        # SQL text
    assert len(found("")) == 2                             # empty search shows all


def test_hand_written_file_without_header_still_appears(tmp_path):
    (tmp_path / "my_scratch_query.sql").write_text("SELECT 1\n", encoding="utf-8")
    [entry] = library.entries(tmp_path)
    assert (entry.name, entry.description, entry.sql) == ("my scratch query", "", "SELECT 1")


def test_delete_removes_the_file(tmp_path):
    entry = library.save("Temp", "to delete", "SELECT 1", folder=tmp_path)
    library.delete(entry.slug, folder=tmp_path)
    assert library.entries(tmp_path) == []
    with pytest.raises(library.LibraryError):
        library.delete(entry.slug, folder=tmp_path)


def test_entries_sorted_by_name_and_missing_folder_is_empty(tmp_path):
    for n in ["beta", "Alpha", "gamma"]:
        library.save(n, "d", "SELECT 1", folder=tmp_path)
    assert [e.name for e in library.entries(tmp_path)] == ["Alpha", "beta", "gamma"]
    assert library.entries(tmp_path / "nope") == []


def test_library_survives_reset_and_reload_because_it_is_files():
    # The library lives outside data/, which resets and reloads rebuild.
    assert "data" not in library.LIBRARY_DIR.parts[-3:]
    assert library.LIBRARY_DIR.parts[-2:] == ("sql", "library")
