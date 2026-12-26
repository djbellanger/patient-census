"""Stories 8.1 and 8.2: the SQL library, the product owner's own saved queries.

Each entry is a .sql file in sql/library/ that opens with a header
(story 8.2):

    -- Title:    #1001 No allergy record (LEFT JOIN / IS NULL)
    -- Ask:      Which living patients have no allergy on file?
    -- Pattern:  anti-join, LEFT JOIN / IS NULL
    -- Gotchas:  what went wrong or could, and the fix
    --           (a field can run over several comment lines)
    -- Dialect:  what changes in Oracle and SQL Server
    -- Author:   Dennis Bellanger
    -- Date:     2026-12-21

    SELECT ...

The header ends at the first blank line. Files, not database rows:
resets and ETL reloads rebuild census.db, and they must never erase the
library. A hand-written .sql file without a header works too; its file
name is used as the title.

sql/LIBRARY.md is the table of contents, built from the headers by
write_index(). It is rebuilt on every save and delete; after a hand
edit, run scripts/library_index.py.

This module has no Streamlit code in it, so it can be tested on its own.
"""

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import query_runner

LIBRARY_DIR = query_runner.SQL_DIR / "library"
DEFAULT_AUTHOR = "Dennis Bellanger"
FIELDS = ("title", "ask", "pattern", "gotchas", "dialect", "author", "date")
KEY_LINE = re.compile(r"^--\s*(" + "|".join(FIELDS) + r")\s*:\s?(.*)$", re.IGNORECASE)
LABEL_WIDTH = len("-- Gotchas:  ")      # where values start, so headers line up


class LibraryError(Exception):
    """A save or delete the library refuses. The message is shown to the user."""


@dataclass
class Entry:
    slug: str            # file name without .sql
    title: str
    ask: str
    pattern: str
    gotchas: str
    dialect: str
    author: str
    date: str
    sql: str             # the query, without the header

    @property
    def patterns(self):
        """'anti-join, LEFT JOIN / IS NULL' -> ['anti-join', 'LEFT JOIN / IS NULL']"""
        return [p.strip() for p in re.split(r"[,;\n]", self.pattern) if p.strip()]

    @property
    def has_sql(self):
        return bool(query_runner.strip_comments(self.sql).strip())

    @property
    def purpose(self):
        """The Ask on one line, for the index."""
        return " ".join(self.ask.split())

    def matches(self, text):
        """Case-insensitive search across every header field and the SQL."""
        text = text.lower().strip()
        fields = (self.title, self.ask, self.pattern, self.gotchas, self.dialect, self.sql)
        return not text or any(text in field.lower() for field in fields)


def slugify(title):
    """'#1002 Two or more high-criticality allergies' -> '1002_two_or_more_high_criticality_allergies'"""
    slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")
    return slug[:60] or "query"


def parse(path):
    """Read one library file into an Entry."""
    meta = {}
    current = None
    lines = path.read_text(encoding="utf-8").splitlines()
    end = len(lines)
    for i, line in enumerate(lines):
        stripped = line.strip()
        match = KEY_LINE.match(stripped)
        if match:
            current = match.group(1).lower()
            meta[current] = match.group(2).strip()
        elif current and stripped.startswith("--"):
            more = stripped[2:].strip()           # a field running onto the next line
            meta[current] = f"{meta[current]}\n{more}".strip()
        else:
            end = i                               # blank line or SQL: the header is over
            break
    body = "\n".join(lines[end:] if meta else lines).strip()
    return Entry(slug=path.stem,
                 title=meta.get("title") or path.stem.replace("_", " "),
                 **{f: meta.get(f, "") for f in FIELDS if f != "title"},
                 sql=body)


def entries(folder=None):
    """Every entry in the library, sorted by title."""
    folder = Path(folder or LIBRARY_DIR)
    if not folder.exists():
        return []
    return sorted((parse(p) for p in folder.glob("*.sql")), key=lambda e: e.title.lower())


def header(title, ask, pattern, gotchas, dialect, author, day):
    """The 7-line header (longer when a field runs over several lines)."""
    out = []
    for label, value in [("Title", title), ("Ask", ask), ("Pattern", pattern),
                         ("Gotchas", gotchas), ("Dialect", dialect),
                         ("Author", author), ("Date", day)]:
        first, *rest = (value.strip().splitlines() or [""])
        out.append(f"-- {label + ':':<{LABEL_WIDTH - 3}}{first.strip()}".rstrip())
        out += [f"--{' ' * (LABEL_WIDTH - 2)}{line.strip()}".rstrip() for line in rest if line.strip()]
    return "\n".join(out)


def save(title, ask, pattern, sql, gotchas="", dialect="", author=DEFAULT_AUTHOR,
         replace=False, folder=None, index=None):
    """Save a query. Returns the Entry. Raises LibraryError with a clear reason."""
    title = " ".join(title.split())
    ask = " ".join(ask.split())                   # one line, however it was typed
    pattern = " ".join(pattern.split())
    for value, label in [(title, "a Title"), (ask, "the Ask (the request in plain English)"),
                         (pattern, "the Pattern (for example: anti-join)")]:
        if not value:
            raise LibraryError(f"Add {label}.")
    try:
        query_runner.check_console_sql(sql)       # same read-only rules as the Query tab
    except query_runner.RefusedQuery as exc:
        raise LibraryError(f"Not saved. {exc}") from exc

    folder = Path(folder or LIBRARY_DIR)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{slugify(title)}.sql"
    if path.exists() and not replace:
        raise LibraryError(f'"{parse(path).title}" already exists. Tick "Replace" to overwrite it, '
                           "or choose another title.")
    text = header(title, ask, pattern, gotchas.strip() or "None noted.", dialect,
                  " ".join(author.split()) or DEFAULT_AUTHOR, date.today().isoformat())
    path.write_text(f"{text}\n\n{sql.strip()}\n", encoding="utf-8")
    write_index(folder, index)
    return parse(path)


def update(slug, sql, gotchas, folder=None, index=None):
    """Story 8.4: change an entry's SQL and Gotchas in place. Every other field is kept."""
    folder = Path(folder or LIBRARY_DIR)
    path = folder / f"{slug}.sql"
    if not path.exists():
        raise LibraryError("That entry is gone. Reload the page.")
    try:
        query_runner.check_console_sql(sql)       # same read-only rules as the Query tab
    except query_runner.RefusedQuery as exc:
        raise LibraryError(f"Not saved. {exc}") from exc
    old = parse(path)
    text = header(old.title, old.ask, old.pattern, gotchas.strip() or "None noted.", old.dialect,
                  old.author or DEFAULT_AUTHOR, date.today().isoformat())
    path.write_text(f"{text}\n\n{sql.strip()}\n", encoding="utf-8")
    write_index(folder, index)
    return parse(path)


def delete(slug, folder=None, index=None):
    folder = Path(folder or LIBRARY_DIR)
    path = folder / f"{slug}.sql"
    if not path.exists():
        raise LibraryError("That entry is already gone.")
    path.unlink()
    write_index(folder, index)


# ---------------------------------------------------------------- the index

def index_path(folder=None, index=None):
    return Path(index) if index else Path(folder or LIBRARY_DIR).parent / "LIBRARY.md"


def _cell(text):
    return " ".join(text.split()).replace("|", "\\|")


def status(entry):
    notes = []
    if not entry.has_sql:
        notes.append("SQL to add")
    if not entry.dialect.strip():
        notes.append("Dialect to review")
    return ", ".join(notes)


def build_index(folder=None):
    """sql/LIBRARY.md as text: a table of every script, then one section per pattern."""
    folder = Path(folder or LIBRARY_DIR)
    all_entries = entries(folder)
    rel = folder.name
    lines = ["# SQL library index", "",
             f"Table of contents for `sql/{rel}/`, built from each file's header. "
             "The app rebuilds it on every save and delete. After editing a library file by hand, "
             "run `python scripts/library_index.py`. Don't edit this file by hand.", ""]
    if not all_entries:
        return "\n".join(lines + ["The library is empty.", ""])

    lines += ["## All scripts", "",
              "| Title | Purpose | Pattern | Status |",
              "|---|---|---|---|"]
    for e in all_entries:
        lines.append(f"| [{_cell(e.title)}]({rel}/{e.slug}.sql) | {_cell(e.purpose)} "
                     f"| {_cell(', '.join(e.patterns))} | {status(e)} |")

    groups = {}                                   # pattern (any case) -> entries using it
    for e in all_entries:
        for p in e.patterns:
            groups.setdefault(p.lower(), (p, []))[1].append(e)
    lines += ["", "## By pattern", ""]
    for key in sorted(groups):
        label, members = groups[key]
        lines += [f"### {label}", ""]
        lines += [f"- [{e.title}]({rel}/{e.slug}.sql): {e.purpose}" for e in members]
        lines.append("")
    return "\n".join(lines)


def write_index(folder=None, index=None):
    path = index_path(folder, index)
    path.write_text(build_index(folder), encoding="utf-8")
    return path


def index_is_current(folder=None, index=None):
    path = index_path(folder, index)
    return path.exists() and path.read_text(encoding="utf-8") == build_index(folder)
