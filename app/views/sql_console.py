"""F5 SQL console. Story 2.3 (query log tab), stories 2.4 and 2.5 (query tab), and
stories 8.1, 8.2, and 8.4 (library tab)."""

import sqlite3

import pandas as pd
import streamlit as st

import dictionary
import library
import query_runner
import sql_helper
from state import DB_PATH, query_log

EXAMPLE = "SELECT name, birth_date, sex\nFROM patient\nWHERE deceased = 0\nLIMIT 20"


def render():
    st.title("SQL console")
    apply_pending_load()
    log_tab, query_tab, library_tab = st.tabs(["Query log", "Query", "Library"])
    with query_tab:   # run the query tab first so a new query shows in the log right away
        render_query_tab()
    with library_tab:
        render_library_tab()
    with log_tab:
        render_log_tab()


def apply_pending_load():
    """Story 8.1: put a library entry into the Query tab's text box.

    Streamlit won't let a widget's value change after the widget is drawn,
    so "Load" stores the query and reruns; this runs before the box exists.
    """
    st.session_state.setdefault("console_sql", "")
    pending = st.session_state.pop("pending_load", None)
    if pending:
        name, sql = pending
        st.session_state.console_sql = sql
        st.session_state.console_result = None
        st.session_state.console_error = None
        st.toast(f'Loaded "{name}". Open the Query tab to run it.')


def render_log_tab():
    """Story 2.3: every query the app ran this session, newest first."""
    entries = query_log().entries
    if not entries:
        st.caption("No queries yet. Every query the app runs will appear here, newest first.")
        return
    st.caption(f"{len(entries)} queries this session, newest first. "
               "The log resets when you refresh the page.")
    for i, e in enumerate(entries):
        if e.error:
            label = f"{e.ran_at}  ·  {e.name}  ·  FAILED  ·  {e.ms} ms"
        else:
            label = f"{e.ran_at}  ·  {e.name}  ·  {len(e.rows):,} rows  ·  {e.ms} ms"
        if e.truncated:
            label += "  ·  capped"
        with st.expander(label, expanded=(i == 0)):
            if e.error:
                st.error(f"SQLite says: {e.error}")
            st.code(e.sql.strip(), language="sql")
            if e.params:
                st.caption("Parameters: " + ", ".join(f":{k} = {v!r}" for k, v in e.params.items()))


def render_query_tab():
    """Story 2.4: read-only ad hoc SQL with a 1,000-row cap."""
    st.caption(f"Read-only. SELECT or WITH only, one statement, first "
               f"{query_runner.ROW_CAP:,} rows shown.")
    render_builder()
    sql = st.text_area("SQL", height=180, key="console_sql",
                       placeholder=f"Build it with the bar above, or type it here. For example:\n\n{EXAMPLE}")
    if st.button("Run", type="primary"):
        st.session_state.console_result = None
        st.session_state.console_error = None
        try:
            st.session_state.console_result = query_runner.run_console(DB_PATH, sql, query_log())
        except query_runner.RefusedQuery as exc:
            st.session_state.console_error = ("refused", str(exc))
        except (sqlite3.Error, FileNotFoundError) as exc:
            st.session_state.console_error = ("error", f"SQLite error: {exc}")

    error = st.session_state.get("console_error")
    result = st.session_state.get("console_result")
    if error:
        kind, message = error
        (st.warning if kind == "refused" else st.error)(message)
    elif result:
        note = f"{len(result.rows):,} rows in {result.ms} ms"
        if result.truncated:
            note += f". Capped: only the first {query_runner.ROW_CAP:,} rows are shown"
        st.caption(note)
        st.dataframe(pd.DataFrame(result.rows, columns=result.columns),
                     use_container_width=True, hide_index=True)
        render_save_form(result.sql)


def change_sql(new_sql):
    """Replace the text in the SQL box, keeping the old text for Undo.

    Runs as a button callback, before the box is redrawn, which is the
    only time Streamlit allows a widget's value to change.
    """
    state = st.session_state
    if state.console_sql != state.get("console_built"):
        state.console_history = []               # typed or loaded since: undo starts from here
    state.console_history.append(state.console_sql)
    state.console_sql = state.console_built = new_sql


def add_piece(piece, item=False, table=None):
    if table:
        st.session_state.console_table = table   # so FROM can suggest the table you just used
    change_sql(sql_helper.insert(st.session_state.console_sql, piece, item))


def add_typed(key, convert):
    """Add what was typed in the bar's own text box: a value or a new column name."""
    text = convert(st.session_state[key]) if st.session_state[key].strip() else ""
    if text:
        change_sql(sql_helper.insert(st.session_state.console_sql, text))


def undo_change():
    st.session_state.console_sql = st.session_state.console_built = st.session_state.console_history.pop()


def render_builder():
    """Story 2.5: one bar that offers only what can come next in the query.

    Table and column names come from the data dictionary, so no query runs here.
    """
    state = st.session_state
    sql = state.console_sql
    step = sql_helper.next_step(sql)
    with st.container(border=True):
        where, undo, clear = st.columns([5, 1.2, 1.2], vertical_alignment="center")
        used = sql_helper.path(sql)
        where.markdown((" → ".join(used) + "  \n" if used else "") + f"**{step.prompt}**")
        undo.button("Undo", key="build_undo", on_click=undo_change, use_container_width=True,
                    disabled=not state.get("console_history") or state.get("console_built") != sql,
                    help="Takes back the last piece, if you haven't typed since.")
        clear.button("Clear", key="build_clear", on_click=change_sql, args=("",),
                     use_container_width=True, disabled=not sql)
        render_picker(step, sql)
        per_row = 5
        for start in range(0, len(step.pieces), per_row):
            for column, piece in zip(st.columns(per_row), step.pieces[start:start + per_row]):
                meaning, example = sql_helper.PIECES[piece]
                column.button(piece.replace("*", "\\*"), key=f"build_{piece}", help=f"{meaning}\n\n`{example}`",
                              on_click=add_piece, args=(piece, piece in {"*", "COUNT(*)", "CASE"}),
                              use_container_width=True)


def render_picker(step, sql):
    """The one input this step needs, with its Add button."""
    if not step.picker:
        return
    _, sections = dictionary.load()
    used = sql_helper.tables_used(sql, sections)
    if step.picker == "column":
        left, middle, add = st.columns([3, 3, 1.4], vertical_alignment="bottom")
        choices = used or list(sections)         # after FROM, only the tables in the query
        suggested = state_table(choices)
        table = left.selectbox("Table", choices, index=choices.index(suggested),
                               key=f"build_table_{'_'.join(used)}")
        meanings = dictionary.columns(sections[table])
        name = middle.selectbox("Column", list(meanings), key=f"build_column_{table}")
        prefix = len(used) > 1
        if not used:
            prefix = st.checkbox("I'm going to join tables", key="build_prefix",
                                 help="Writes `patient.name` instead of `name`, so SQL knows which "
                                      "table you mean when two tables share a column name.")
        add.button("Add", key="build_add", type="primary", use_container_width=True, on_click=add_piece,
                   args=(f"{table}.{name}" if prefix else name, True, table))
        st.caption(f"**{name}:** {meanings[name]}")
    elif step.picker == "table":
        left, add = st.columns([6, 1.4], vertical_alignment="bottom")
        choices = [t for t in sections if t not in used]
        table = left.selectbox("Table", choices, index=choices.index(state_table(choices)), key="build_from")
        add.button("Add", key="build_add", type="primary", use_container_width=True,
                   on_click=add_piece, args=(table,))
        grain = sections[table].split("**One row is:** ")[1].splitlines()[0]
        st.caption(f"**One row is:** {grain}")
    elif step.picker == "operator":
        left, add = st.columns([6, 1.4], vertical_alignment="bottom")
        choice = left.selectbox("Comparison", list(sql_helper.OPERATORS), key="build_operator",
                                format_func=lambda o: f"{o}   {sql_helper.OPERATORS[o]}")
        add.button("Add", key="build_add", type="primary", use_container_width=True,
                   on_click=add_piece, args=(choice,))
    else:
        naming = step.picker == "name"
        key = "build_name" if naming else "build_value"
        with st.form(f"{key}_form", clear_on_submit=True, border=False):
            left, add = st.columns([6, 1.4], vertical_alignment="bottom")
            left.text_input("New name" if naming else "Value (words get their quotes for you)", key=key)
            add.form_submit_button("Add", type="primary", use_container_width=True, on_click=add_typed,
                                   args=(key, sql_helper.as_name if naming else sql_helper.as_value))


def state_table(choices):
    """The table last picked in the bar, if it's one of the choices."""
    last = st.session_state.get("console_table")
    return last if last in choices else choices[0]


def render_save_form(sql):
    """Stories 8.1 and 8.2: save the query that just ran (not later edits to the box)."""
    with st.expander("Save to library"):
        with st.form("save_to_library", clear_on_submit=False):
            title = st.text_input("Title", placeholder="e.g. #1003 Patients with no encounters")
            ask = st.text_input("Ask: the request in plain English, as the requester would say it",
                                placeholder="e.g. Which living patients have never had a visit?")
            pattern = st.text_input("Pattern: the SQL patterns used, separated by commas",
                                    placeholder="e.g. anti-join, NOT EXISTS")
            gotchas = st.text_area("Gotchas: bugs you hit or traps to watch for, and the fix (optional)",
                                   height=90)
            dialect = st.text_area("Dialect: what changes in Oracle and SQL Server "
                                   "(optional; leave blank and Claude fills it in on review)", height=70)
            author = st.text_input("Author", value=library.DEFAULT_AUTHOR)
            replace = st.checkbox("Replace an entry with the same title")
            if st.form_submit_button("Save"):
                try:
                    entry = library.save(title, ask, pattern, sql, gotchas=gotchas, dialect=dialect,
                                         author=author, replace=replace)
                    st.success(f'Saved "{entry.title}" to sql/library/{entry.slug}.sql '
                               "and updated sql/LIBRARY.md")
                except library.LibraryError as exc:
                    st.warning(str(exc))


def close_editor():
    st.session_state.edit_entry = None


def render_edit_form(entry):
    """Story 8.4: write or change an entry's SQL and Gotchas without retyping its other fields.

    The query runs first, so an entry can't be saved with SQL that fails.
    """
    with st.form(f"edit_{entry.slug}"):
        sql = st.text_area("SQL", value=entry.sql if entry.has_sql else "", height=280,
                           key=f"edit_sql_{entry.slug}")
        gotchas = st.text_area("Gotchas: bugs you hit or traps to watch for, and the fix (optional)",
                               value=entry.gotchas, height=120, key=f"edit_gotchas_{entry.slug}")
        save, cancel, _ = st.columns([2, 1, 3])
        saved = save.form_submit_button("Run and save", type="primary")
        cancel.form_submit_button("Cancel", on_click=close_editor)
    if not saved:
        return
    try:
        result = query_runner.run_console(DB_PATH, sql, query_log())
        library.update(entry.slug, sql, gotchas)
    except (query_runner.RefusedQuery, library.LibraryError) as exc:
        st.warning(str(exc))
    except (sqlite3.Error, FileNotFoundError) as exc:
        st.error(f"Not saved. SQLite error: {exc}")
    else:
        close_editor()
        st.session_state.saved_entry = entry.slug
        st.toast(f'Saved "{entry.title}". The query returned {len(result.rows):,} rows.')
        st.rerun()


def render_library_tab():
    """Stories 8.1, 8.2, and 8.4: browse, search, load, edit, and delete saved queries."""
    all_entries = library.entries()
    if not all_entries:
        st.caption("Your library is empty. Run a query in the Query tab, then use "
                   "\"Save to library\" under the results. Saved queries are files in "
                   "sql/library/, so resets and reloads never erase them.")
        return
    search = st.text_input("Search titles, asks, patterns, gotchas, dialect notes, or SQL",
                           key="library_search")
    found = [e for e in all_entries if e.matches(search)]
    st.caption(f"{len(found)} of {len(all_entries)} saved queries  ·  files in sql/library/  ·  "
               "index in sql/LIBRARY.md")

    confirm = st.session_state.get("confirm_delete")
    editing = st.session_state.get("edit_entry")
    saved = st.session_state.pop("saved_entry", None)      # keep the card open after a save
    for entry in found:
        note = library.status(entry)
        with st.expander(entry.title + (f"  ·  {note}" if note else ""),
                         expanded=entry.slug in (editing, saved)):
            # st.text, not markdown: SQL text like -- or * must show as typed
            st.markdown("**Ask**")
            st.text(entry.purpose or "(blank)")
            st.markdown("**Pattern**")
            st.text(entry.pattern or "(blank)")
            if entry.has_sql:
                st.code(entry.sql, language="sql")
            else:
                note = " ".join(line.lstrip("-").strip() for line in entry.sql.splitlines())
                st.info(f"No SQL in this file yet. {note}".strip(), icon=None)
            st.markdown("**Gotchas**")
            st.text(entry.gotchas or "None noted.")
            st.markdown("**Dialect (Oracle, SQL Server)**")
            st.text(entry.dialect or "Not filled in yet. Ask Claude to review it.")
            st.caption(f"sql/library/{entry.slug}.sql  ·  {entry.author or 'no author'}"
                       + (f"  ·  {entry.date}" if entry.date else ""))
            if editing == entry.slug:
                render_edit_form(entry)
                continue
            edit, load, remove, _ = st.columns([1.2, 2, 1, 2])
            if edit.button("Edit SQL" if entry.has_sql else "Add SQL", key=f"edit_open_{entry.slug}",
                           type="secondary" if entry.has_sql else "primary"):
                st.session_state.edit_entry = entry.slug
                st.rerun()
            if load.button("Load into Query tab", key=f"load_{entry.slug}", type="primary",
                           disabled=not entry.has_sql):
                st.session_state.pending_load = (entry.title, entry.sql)
                st.rerun()
            if confirm == entry.slug:
                st.warning(f'Delete "{entry.title}"? This removes the file.')
                yes, no, _ = st.columns([2, 1, 3])
                if yes.button("Yes, delete", key=f"yes_{entry.slug}"):
                    library.delete(entry.slug)
                    st.session_state.confirm_delete = None
                    st.rerun()
                if no.button("Cancel", key=f"no_{entry.slug}"):
                    st.session_state.confirm_delete = None
                    st.rerun()
            elif remove.button("Delete", key=f"del_{entry.slug}"):
                st.session_state.confirm_delete = entry.slug
                st.rerun()
