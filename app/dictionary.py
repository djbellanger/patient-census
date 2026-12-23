"""Story 4.3: reads docs/DATA_DICTIONARY.md for the Data dictionary page.

The document is the single source: the page shows it, and a test checks
it against the schema. Each table is a "## table_name" section.

This module has no Streamlit code in it, so it can be tested on its own.
"""

import re

import query_runner

PATH = query_runner.ROOT / "docs" / "DATA_DICTIONARY.md"
COLUMN_ROW = re.compile(r"^\| `(\w+)` \|\s*(\S.*?)\s*\|$", re.MULTILINE)


def load(path=PATH):
    """Return (intro text, {table name: section text}), in document order."""
    text = path.read_text(encoding="utf-8")
    intro, *parts = re.split(r"^## ", text, flags=re.MULTILINE)
    intro = re.sub(r"\A# .*\n", "", intro).strip()    # the page has its own title
    sections = {}
    for part in parts:
        name, _, body = part.partition("\n")
        sections[name.strip()] = body.strip()
    return intro, sections


def columns(section):
    """{column name: meaning} from a section's table."""
    return dict(COLUMN_ROW.findall(section))
