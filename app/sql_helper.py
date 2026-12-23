"""Story 2.5: the Query tab's step-by-step builder.

next_step() reads the query written so far and says what can come next,
so the page only offers those pieces. insert() adds one piece to the end.
It never writes a whole query: which pieces to use is the analyst's job.

The step always comes from the text itself, so clicking and typing by
hand can be mixed freely. SQL the builder doesn't recognize is left
alone, and the bar picks up again at the next keyword it knows.

This module has no Streamlit code in it, so it can be tested on its own.
"""

import re
from dataclasses import dataclass, field

from query_runner import strip_comments

# piece: (what it does, example)
PIECES = {
    "SELECT": ("Which columns to show.", "SELECT name, sex"),
    "*": ("Every column.", "SELECT *"),
    "COUNT(*)": ("Count rows.", "SELECT class, COUNT(*)"),
    "CASE": ("Sort rows into labels you choose.",
             "CASE WHEN class = 'EMER' THEN 'Emergency' ELSE 'Other' END"),
    "WHEN": ("If this test is true...", "WHEN class = 'EMER' THEN 'Emergency'"),
    "THEN": ("...use this label.", "THEN 'Emergency'"),
    "ELSE": ("The label when no test was true.", "ELSE 'Other'"),
    "END": ("Finish the CASE.", "ELSE 'Other' END"),
    "AS": ("Give a column a new name in the results.", "COUNT(*) AS visits"),
    "FROM": ("Which table to read.", "FROM patient"),
    "JOIN": ("Add a second table. Keeps only rows that match in both.",
             "JOIN encounter ON encounter.patient_id = patient.patient_id"),
    "LEFT JOIN": ("Add a second table. Keeps every row from the first, even with no match.",
                  "LEFT JOIN encounter ON encounter.patient_id = patient.patient_id"),
    "ON": ("How the two tables match up.", "ON encounter.patient_id = patient.patient_id"),
    "WHERE": ("Keep only the rows that pass a test. Runs before grouping.", "WHERE sex = 'female'"),
    "AND": ("Add another test. Both must be true.", "AND deceased = 0"),
    "OR": ("Add another test. Either can be true.", "OR sex = 'male'"),
    "GROUP BY": ("Make one result row per group.", "GROUP BY class"),
    "HAVING": ("Keep only the groups that pass a test. Runs after grouping.", "HAVING COUNT(*) > 10"),
    "ORDER BY": ("Sort the results.", "ORDER BY start_at"),
    "DESC": ("Highest or newest first.", "ORDER BY start_at DESC"),
    "LIMIT": ("Show only the first few rows.", "LIMIT 20"),
    ")": ("Close the parentheses.", "COUNT(patient_id)"),
}

OPERATORS = {
    "=": "is equal to",
    "<>": "is not equal to",
    ">": "is more than",
    ">=": "is at least",
    "<": "is less than",
    "<=": "is at most",
    "LIKE": "matches a pattern, where % means anything: 'A%' starts with A",
    "IS NULL": "is blank",
    "IS NOT NULL": "is not blank",
}

NEW_LINE = {"FROM", "JOIN", "LEFT JOIN", "WHERE", "GROUP BY", "HAVING", "ORDER BY", "LIMIT"}
LIST_CLAUSES = {"SELECT", "GROUP BY", "ORDER BY"}             # items are separated by commas
TESTS = {"WHERE", "ON", "HAVING", "WHEN"}                     # clauses that hold a true or false test
CLAUSES = NEW_LINE | {"SELECT", "ON"}
COMPARE = {"=", "==", "<>", "!=", ">", ">=", "<", "<=", "LIKE", "IN", "IS", "BETWEEN"}
MATH = {"+", "-", "/", "%", "||"}

TOKEN = re.compile(r"""'(?:[^']|'')*'?|"[^"]*"?|(?:LEFT|INNER|CROSS)(?:\s+OUTER)?\s+JOIN\b|(?:GROUP|ORDER)\s+BY\b
                       |[:@]?\w+(?:\.\w+)*|<>|<=|>=|!=|==|\|\||\S""", re.IGNORECASE | re.VERBOSE)


@dataclass
class Level:
    """Where one level of the query stands. Parentheses and CASE open a new level."""
    kind: str = "query"          # query, parens, or case
    clause: str = ""
    waiting: bool = True         # the last piece needs something after it
    compared: bool = False       # the current test already has its = or >
    between: bool = False        # BETWEEN is still owed its AND
    alias: str = ""              # "" none, "due" just after AS, "done" once named


@dataclass
class Step:
    prompt: str
    picker: str = ""             # column, table, operator, value, name, or "" for none
    pieces: list = field(default_factory=list)


def tokens(sql):
    out = []
    for token in TOKEN.findall(strip_comments(sql)):
        word = " ".join(token.upper().split())
        if word.endswith(" JOIN"):
            word = "LEFT JOIN" if word.startswith("LEFT") else "JOIN"
        out.append((word, token))
    return out


def read(sql):
    """Walk through the query and return its open levels, innermost last."""
    levels = [Level()]
    for word, _ in tokens(sql):
        now = levels[-1]
        if word == ";":
            continue
        if word == "(":
            levels.append(Level("parens"))
        elif word == ")":
            if now.kind == "parens":
                levels.pop()
            levels[-1].waiting = False
        elif word == "CASE":
            levels.append(Level("case", "CASE"))
        elif word == "END":
            if now.kind == "case":
                levels.pop()
            levels[-1].waiting = False
        elif word in {"UNION", "ALL", "EXCEPT", "INTERSECT"}:
            now.clause, now.waiting = "", True
        elif word in CLAUSES or (now.kind == "case" and word in {"WHEN", "THEN", "ELSE"}):
            now.clause, now.waiting, now.compared, now.alias = word, True, False, ""
        elif word == "AND" and now.between:
            now.between, now.waiting = False, True
        elif word in {"AND", "OR"}:
            now.waiting, now.compared = True, False
        elif word == ",":
            now.waiting, now.alias = True, ""
        elif word in {"NOT", "DISTINCT"} or word in MATH or (word == "*" and not now.waiting):
            now.waiting = True
        elif word == "AS":
            now.waiting, now.alias = True, "due"
        elif word in COMPARE:
            now.waiting, now.compared, now.between = True, True, word == "BETWEEN"
        else:                                                  # a name, number, text, or *
            now.waiting = False
            if now.alias == "due":
                now.alias = "done"
    return levels


def next_step(sql):
    """What can come next, as a Step."""
    levels = read(sql)
    now = levels[-1]
    close = [")"] if now.kind == "parens" else []
    if not tokens(sql):
        return Step("Every query starts with SELECT.", pieces=["SELECT"])
    if now.alias == "due":
        return Step("What should this column be called?", "name")

    clause, waiting = now.clause, now.waiting
    if clause == "SELECT":
        if waiting:
            return Step("What do you want to see?", "column", ["*", "COUNT(*)", "CASE"])
        rename = [] if now.alias else ["AS"]
        return Step("Add another column, or say which table to read.", "column",
                    ["COUNT(*)", "CASE", *rename, "FROM"] + close)
    if clause == "CASE":
        return Step("Start your first test.", pieces=["WHEN"])
    if clause in {"THEN", "ELSE"}:
        if waiting:
            return Step("What label should those rows get?", "value")
        if clause == "ELSE":
            return Step("Finish the CASE.", pieces=["END"])
        return Step("Add another test, a label for everything else, or finish.", pieces=["WHEN", "ELSE", "END"])
    if clause in {"FROM", "JOIN", "LEFT JOIN"}:
        if waiting:
            return Step("Which table?", "table")
        if clause != "FROM":
            return Step("Say how the two tables match.", pieces=["ON"])
        return Step("That's a full query. Run it, or keep building.",
                    pieces=["WHERE", "GROUP BY", "ORDER BY", "LIMIT", "JOIN", "LEFT JOIN"] + close)
    if clause in TESTS:
        if waiting and not now.compared:
            return Step("Which column do you want to test?", "column", ["COUNT(*)"] if clause == "HAVING" else [])
        if waiting:
            if clause == "ON":
                return Step("Match it to which column?", "column")
            return Step("Compare it to what?", "value")
        if not now.compared:
            return Step("How do you want to compare it?", "operator")
        if clause == "WHEN":
            return Step("Add to this test, or give its label.", pieces=["THEN", "AND", "OR"])
        after = {"WHERE": ["AND", "OR", "GROUP BY", "ORDER BY", "LIMIT"],
                 "ON": ["WHERE", "GROUP BY", "ORDER BY", "LIMIT", "AND", "JOIN", "LEFT JOIN"],
                 "HAVING": ["AND", "OR", "ORDER BY", "LIMIT"]}[clause]
        return Step("That's a full query. Run it, or keep building.", pieces=after + close)
    if clause == "GROUP BY":
        if waiting:
            return Step("One result row for each what?", "column")
        return Step("Run it, add another column, or keep building.", "column",
                    ["HAVING", "ORDER BY", "LIMIT"] + close)
    if clause == "ORDER BY":
        if waiting:
            return Step("Sort by what?", "column", ["COUNT(*)"])
        desc = [] if tokens(sql)[-1][0] in {"DESC", "ASC"} else ["DESC"]
        return Step("Run it, add another column, or keep building.", "column", desc + ["LIMIT"] + close)
    if clause == "LIMIT":
        if waiting:
            return Step("How many rows?", "value")
        return Step("Your query is done. Run it.", pieces=close)
    if now.kind == "parens":
        if waiting:
            return Step("What goes inside the parentheses?", "column", ["*", "SELECT"])
        return Step("Close the parentheses when you're ready.", pieces=[")"])
    return Step("Keep typing. The bar picks up again at the next keyword it knows.", pieces=["SELECT"])


def path(sql):
    """The clauses used so far at the current level, such as ['SELECT', 'FROM']."""
    seen = [[]]
    for word, _ in tokens(sql):
        if word == "(":
            seen.append([])
        elif word == ")" and len(seen) > 1:
            seen.pop()
        elif word in {"UNION", "EXCEPT", "INTERSECT"}:
            seen[-1] = []
        elif word in CLAUSES:
            seen[-1].append(word)
    return seen[-1]


def tables_used(sql, known):
    """Known tables named after FROM or JOIN, in order."""
    found, words = [], tokens(sql)
    for (before, _), (_, name) in zip(words, words[1:]):
        if before in {"FROM", "JOIN", "LEFT JOIN"} and name.lower() in known and name.lower() not in found:
            found.append(name.lower())
    return found


def as_value(text):
    """Turn what was typed into a SQL value: numbers as they are, words in quotes."""
    text = text.strip()
    if re.fullmatch(r"[+-]?\d+(\.\d+)?", text) or re.fullmatch(r"'(?:[^']|'')*'", text) or text.startswith(":"):
        return text
    return "'" + text.replace("'", "''") + "'"


def as_name(text):
    """Turn what was typed into a safe column name: 'Total visits' -> total_visits"""
    name = re.sub(r"\W+", "_", text.strip().lower()).strip("_")
    return f"n_{name}" if name[:1].isdigit() else name


def insert(sql, piece, item=False):
    """Return the query with one piece added at the end.

    item: the piece is a column or value, so it may need a comma first.
    """
    base = sql.rstrip()
    if base.endswith(";"):
        base = base[:-1].rstrip()                 # more is coming, so it isn't the end
    if not base:
        return piece + " "
    now = read(base)[-1]
    if item and not now.waiting and now.clause in LIST_CLAUSES:
        base += ","
    if piece in NEW_LINE or "--" in base.splitlines()[-1]:
        return f"{base}\n{piece} "                # and never add to the end of a comment
    if base.endswith("(") or piece == ")":
        return f"{base}{piece} "
    return f"{base} {piece} "
