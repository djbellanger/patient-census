"""Story 8.1: the SQL library, the product owner's own saved queries.

Each entry is a .sql file in sql/library/ with a short header:

    -- name: Patients with no encounters
    -- description: Living patients who have never had a visit
    -- saved: 2026-12-21

    SELECT ...

Files, not database rows: resets and ETL reloads rebuild census.db, and
they must never erase the library. A .sql file written by hand and
dropped into the folder works too; without a header, its file name is
used as the name.

This module has no Streamlit code in it, so it can be tested on its own.
"""

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import query_runner

LIBRARY_DIR = query_runner.SQL_DIR / "library"
HEADER = re.compile(r"^--\s*(name|description|saved)\s*:\s*(.*)$", re.IGNORECASE)


class LibraryError(Exception):
    """A save or delete the library refuses. The message is shown to the user."""


@dataclass
class Entry:
    slug: str            # file name without .sql
    name: str
    description: str
    saved: str
    sql: str             # the query, without the header

    def matches(self, text):
        """Case-insensitive search across name, description, and SQL."""
        text = text.lower().strip()
        return not text or any(text in field.lower()
                               for field in (self.name, self.description, self.sql))


def slugify(name):
    """'Duplicate patients (name + DOB)' -> 'duplicate_patients_name_dob'"""
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return slug[:60] or "query"


def parse(path):
    """Read one library file into an Entry."""
    meta = {}
    body = []
    in_header = True
    for line in path.read_text(encoding="utf-8").splitlines():
        match = HEADER.match(line.strip()) if in_header else None
        if match:
            meta[match.group(1).lower()] = match.group(2).strip()
            continue
        if in_header and not line.strip():
            continue                 # blank lines between header and query
        in_header = False
        body.append(line)
    return Entry(slug=path.stem,
                 name=meta.get("name") or path.stem.replace("_", " "),
                 description=meta.get("description", ""),
                 saved=meta.get("saved", ""),
                 sql="\n".join(body).strip())


def entries(folder=None):
    """Every entry in the library, sorted by name."""
    folder = Path(folder or LIBRARY_DIR)
    if not folder.exists():
        return []
    return sorted((parse(p) for p in folder.glob("*.sql")), key=lambda e: e.name.lower())


def save(name, description, sql, replace=False, folder=None):
    """Save a query. Returns the Entry. Raises LibraryError with a clear reason."""
    name = " ".join(name.split())
    description = " ".join(description.split())   # one line, however it was typed
    if not name:
        raise LibraryError("Give the query a name.")
    if not description:
        raise LibraryError("Add a one-line description of what the query does.")
    try:
        query_runner.check_console_sql(sql)       # same read-only rules as the Query tab
    except query_runner.RefusedQuery as exc:
        raise LibraryError(f"Not saved. {exc}") from exc

    folder = Path(folder or LIBRARY_DIR)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{slugify(name)}.sql"
    if path.exists() and not replace:
        raise LibraryError(f'"{parse(path).name}" already exists. Tick "Replace" to overwrite it, '
                           "or choose another name.")
    path.write_text(f"-- name: {name}\n-- description: {description}\n"
                    f"-- saved: {date.today().isoformat()}\n\n{sql.strip()}\n",
                    encoding="utf-8")
    return parse(path)


def delete(slug, folder=None):
    path = Path(folder or LIBRARY_DIR) / f"{slug}.sql"
    if not path.exists():
        raise LibraryError("That entry is already gone.")
    path.unlink()
