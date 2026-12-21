"""Story 2.2: the shared query runner.

Every query the app runs goes through here, so every query is timed and
logged. Two entry points:

- run_named(): runs a reviewed .sql file from sql/ (census, worklists).
- run_console(): runs SQL typed into the query tab, with guardrails.

Both use a read-only connection. The app can look at the reporting
database but never change it.

This module has no Streamlit code in it, so it can be tested on its own.
"""

import re
import sqlite3
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql"
ROW_CAP = 1000

# SQLite asks this filter about every action a statement would take.
# Anything not on this list (INSERT, DELETE, CREATE, PRAGMA, ATTACH...) is denied.
READ_ACTIONS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ,
                sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}


class RefusedQuery(Exception):
    """A query the console will not run. The message is shown to the user."""


class StubQuery(Exception):
    """A .sql file that has no query in it yet (header comment only)."""


@dataclass
class QueryResult:
    name: str
    sql: str
    params: dict
    columns: list
    rows: list
    ms: float
    ran_at: str
    truncated: bool = False
    error: str = None        # SQLite's message when the query failed


@dataclass
class QueryLog:
    """Every query the app has run this session, newest first."""
    entries: list = field(default_factory=list)

    def add(self, result):
        self.entries.insert(0, result)


# ------------------------------------------------------------ connection

class ReadOnlyConnection(sqlite3.Connection):
    """A connection that remembers which actions its authorizer blocked."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.blocked = []


def connect_read_only(db_path):
    """Open the database read-only, with a filter that blocks anything but reads.

    Two layers on purpose: mode=ro means the file can't be written, and the
    authorizer refuses write actions before SQLite even tries them. The
    authorizer is also what lets us say exactly what was blocked.
    """
    if not Path(db_path).exists():
        raise FileNotFoundError(
            f"No database at {db_path}. Run the ETL first: "
            "python etl/load.py --input synthea/output/fhir --db data/census.db")
    # as_uri() builds a correct file: address on Windows (file:///C:/...) and
    # Linux, and escapes spaces and accented letters in folder names.
    conn = sqlite3.connect(Path(db_path).resolve().as_uri() + "?mode=ro", uri=True,
                           factory=ReadOnlyConnection)

    def authorizer(action, arg1, arg2, db_name, trigger):
        if action in READ_ACTIONS:
            return sqlite3.SQLITE_OK
        conn.blocked.append(ACTION_NAMES.get(action, f"do something other than read (code {action})"))
        return sqlite3.SQLITE_DENY

    conn.set_authorizer(authorizer)
    return conn


# Plain-English names for the authorizer's action codes, used in refusals.
ACTION_NAMES = {
    sqlite3.SQLITE_INSERT: "INSERT rows", sqlite3.SQLITE_UPDATE: "UPDATE rows",
    sqlite3.SQLITE_DELETE: "DELETE rows", sqlite3.SQLITE_CREATE_TABLE: "CREATE a table",
    sqlite3.SQLITE_DROP_TABLE: "DROP a table", sqlite3.SQLITE_ALTER_TABLE: "ALTER a table",
    sqlite3.SQLITE_CREATE_INDEX: "CREATE an index", sqlite3.SQLITE_DROP_INDEX: "DROP an index",
    sqlite3.SQLITE_CREATE_VIEW: "CREATE a view", sqlite3.SQLITE_DROP_VIEW: "DROP a view",
    sqlite3.SQLITE_CREATE_TRIGGER: "CREATE a trigger", sqlite3.SQLITE_DROP_TRIGGER: "DROP a trigger",
    sqlite3.SQLITE_PRAGMA: "run a PRAGMA", sqlite3.SQLITE_ATTACH: "ATTACH a database",
    sqlite3.SQLITE_DETACH: "DETACH a database", sqlite3.SQLITE_TRANSACTION: "start a transaction",
    sqlite3.SQLITE_SAVEPOINT: "use a savepoint", sqlite3.SQLITE_REINDEX: "REINDEX",
    sqlite3.SQLITE_ANALYZE: "ANALYZE",
}


# ------------------------------------------------------------- execution

def _execute(conn, name, sql, params, cap=None):
    start = time.perf_counter()
    cur = conn.execute(sql, params or {})
    columns = [d[0] for d in cur.description] if cur.description else []
    if cap is None:
        rows = cur.fetchall()
        truncated = False
    else:
        rows = cur.fetchmany(cap + 1)  # one extra row tells us if there was more
        truncated = len(rows) > cap
        rows = rows[:cap]
    ms = (time.perf_counter() - start) * 1000
    return QueryResult(name=name, sql=sql, params=dict(params or {}), columns=columns,
                       rows=rows, ms=round(ms, 1),
                       ran_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                       truncated=truncated)


def strip_comments(sql):
    """Remove -- line comments and /* block */ comments."""
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    return re.sub(r"--[^\n]*", " ", sql)


def load_sql(name):
    """Read sql/<name>.sql. Raises StubQuery if it holds only comments."""
    path = SQL_DIR / f"{name}.sql"
    sql = path.read_text(encoding="utf-8")
    if not strip_comments(sql).strip().strip(";").strip():
        raise StubQuery(f"sql/{name}.sql has no query yet.")
    return sql


def log_failure(log, name, sql, params, exc, start):
    """A query that ran and failed is still a query the app ran: log it,
    with SQLite's message, so the author can see what went wrong."""
    log.add(QueryResult(name=name, sql=sql, params=dict(params or {}), columns=[],
                        rows=[], ms=round((time.perf_counter() - start) * 1000, 1),
                        ran_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        error=str(exc)))


def run_named(db_path, name, log, params=None):
    """Run sql/<name>.sql with named parameters (:param in the SQL) and log it."""
    sql = load_sql(name)
    conn = connect_read_only(db_path)
    start = time.perf_counter()
    try:
        result = _execute(conn, name, sql, params)
    except sqlite3.Error as exc:
        log_failure(log, name, sql, params, exc, start)
        raise
    finally:
        conn.close()
    log.add(result)
    return result


# --------------------------------------------------------------- console

def check_console_sql(sql):
    """First guardrail: a clear refusal for anything that isn't SELECT or WITH."""
    body = strip_comments(sql).strip()
    if not body:
        raise RefusedQuery("Type a query first.")
    first = body.split(None, 1)[0].upper()
    if first not in ("SELECT", "WITH"):
        raise RefusedQuery(
            f"Refused: this tab is read-only. Queries must start with SELECT or WITH; "
            f"this one starts with {first}.")


def run_console(db_path, sql, log):
    """Run SQL typed into the query tab: read-only, one statement, 1,000-row cap."""
    check_console_sql(sql)
    conn = connect_read_only(db_path)
    name = "Query tab (ad hoc)"
    start = time.perf_counter()
    try:
        result = _execute(conn, name, sql, None, cap=ROW_CAP)
    except sqlite3.ProgrammingError as exc:
        if "one statement" in str(exc):
            raise RefusedQuery(
                "Refused: run one statement at a time (remove the extra ';' statements).") from exc
        log_failure(log, name, sql, None, exc, start)
        raise
    except sqlite3.DatabaseError as exc:
        if conn.blocked:
            raise RefusedQuery(
                "Refused: this tab is read-only, and the query tries to "
                f"{' and '.join(sorted(set(conn.blocked)))}.") from exc
        # An ordinary SQL mistake: log it, and the caller shows SQLite's message.
        log_failure(log, name, sql, None, exc, start)
        raise
    finally:
        conn.close()
    log.add(result)
    return result
