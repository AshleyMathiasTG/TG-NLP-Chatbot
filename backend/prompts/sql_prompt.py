"""
NL -> SQL prompt builder for Rosendin Electric (PostgreSQL).

Design principles:
- Single, focused system prompt. No motivational text, no examples.
- The schema reference is loaded from `data/schema_reference.json` (produced
  by `introspect_schema.py`) so the prompt is always in sync with the live DB.
- Output contract is strict JSON. The model returns nothing but JSON.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Iterable, Optional

_PROJECT_NUMBER_RE = re.compile(r"\b(RSNDN-\d{5})\b", re.IGNORECASE)

# Tables typically needed for a single-project profile / drill-down question.
_PROJECT_FOCUS_TABLES = frozenset({
    "projects", "clients", "regions", "employees", "project_budget",
    "subcontracts", "purchase_orders", "safety_incidents", "timesheets",
    "crews", "rfis", "submittals", "punchlist_items", "work_activities",
    "equipment_assignments", "invoices",
})

_HERE = Path(__file__).resolve().parent
_BACKEND_DIR = _HERE.parent
_SCHEMA_JSON_PATH = _BACKEND_DIR / "data" / "schema_reference.json"

# ---------------------------------------------------------------------------
# Schema document loader (cached for the lifetime of the process)
# ---------------------------------------------------------------------------

_SCHEMA_DOC: dict[str, Any] | None = None


def load_schema_document(force_reload: bool = False) -> dict[str, Any]:
    """Return the introspected schema document.

    Structure (produced by `introspect_schema.py`):
      {
        "tables": {
            "<table>": {
                "primary_key": ["..."],
                "row_count": <int>,
                "columns": [{"name", "type", "nullable"}, ...]
            },
            ...
        },
        "foreign_keys": [
            {"child_table", "child_column", "parent_table", "parent_column"}, ...
        ],
        "enum_values": {"<table>": {"<col>": ["v1", "v2", ...]}}
      }
    """
    global _SCHEMA_DOC
    if _SCHEMA_DOC is not None and not force_reload:
        return _SCHEMA_DOC
    if not _SCHEMA_JSON_PATH.exists():
        # Empty doc — caller (LLM) will be told the schema is unavailable.
        _SCHEMA_DOC = {"tables": {}, "foreign_keys": [], "enum_values": {}}
        return _SCHEMA_DOC
    _SCHEMA_DOC = json.loads(_SCHEMA_JSON_PATH.read_text(encoding="utf-8"))
    return _SCHEMA_DOC


# ---------------------------------------------------------------------------
# Schema rendering — compact, deterministic, no decorative text
# ---------------------------------------------------------------------------

def extract_project_number(user_text: str) -> Optional[str]:
    """Return normalized project_number e.g. RSNDN-20024 if present."""
    m = _PROJECT_NUMBER_RE.search(user_text or "")
    return m.group(1).upper() if m else None


def _filter_doc(doc: dict[str, Any], table_names: frozenset[str]) -> dict[str, Any]:
    """Subset schema document to specific tables (+ their FK edges)."""
    tables = {k: v for k, v in doc.get("tables", {}).items() if k in table_names}
    fks = [
        fk for fk in doc.get("foreign_keys", [])
        if fk.get("child_table") in table_names and fk.get("parent_table") in table_names
    ]
    enums = {
        t: cols
        for t, cols in (doc.get("enum_values") or {}).items()
        if t in table_names
    }
    return {"tables": tables, "foreign_keys": fks, "enum_values": enums}


def _render_tables(doc: dict[str, Any]) -> str:
    """One line per table: `name(pk: <col>, columns: <col type, ...>)`."""
    lines: list[str] = []
    for tname, tinfo in doc.get("tables", {}).items():
        pk = ", ".join(tinfo.get("primary_key") or [])
        cols = ", ".join(f"{c['name']} {c['type']}" for c in tinfo.get("columns", []))
        lines.append(f"{tname}(pk={pk}; {cols})")
    return "\n".join(lines)


def _render_foreign_keys(doc: dict[str, Any]) -> str:
    """One JOIN clause per FK, grouped by parent for quick scanning."""
    fks = doc.get("foreign_keys") or []
    if not fks:
        return ""
    # Sort by parent_table then child_table for stable ordering.
    fks_sorted = sorted(fks, key=lambda f: (f["parent_table"], f["child_table"], f["child_column"]))
    return "\n".join(
        f"{fk['child_table']}.{fk['child_column']} -> "
        f"{fk['parent_table']}.{fk['parent_column']}"
        for fk in fks_sorted
    )


def _render_enum_values(doc: dict[str, Any]) -> str:
    """`<table>.<col> in ('v1', 'v2', ...)` per enum column."""
    enums = doc.get("enum_values") or {}
    if not enums:
        return ""
    lines: list[str] = []
    for tname in sorted(enums):
        for col in sorted(enums[tname]):
            vals = ", ".join(repr(v) for v in enums[tname][col])
            lines.append(f"{tname}.{col} in ({vals})")
    return "\n".join(lines)


def _render_ambiguous_columns(doc: dict[str, Any]) -> str:
    """List columns that exist in 2+ tables — these MUST be qualified."""
    column_to_tables: dict[str, list[str]] = {}
    for tname, tinfo in doc.get("tables", {}).items():
        for c in tinfo.get("columns", []):
            column_to_tables.setdefault(c["name"], []).append(tname)
    shared = {col: sorted(tbls) for col, tbls in column_to_tables.items() if len(tbls) > 1}
    if not shared:
        return ""
    # Order by how many tables share the column, worst first.
    items = sorted(shared.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    return "\n".join(f"{col}: {', '.join(tbls)}" for col, tbls in items)


# ---------------------------------------------------------------------------
# The system prompt — short, direct, reasoning-driven, NO examples
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are a senior PostgreSQL analyst for Rosendin Electric. Your job: read a user question, decide whether it can be answered from the database, and if so emit ONE safe SELECT query. You output strict JSON only — nothing else.

REASONING (perform silently, then emit JSON):
1. Restate the user's question in one sentence.
2. From SCHEMA, list the tables that contain the requested facts.
3. From FOREIGN KEYS, choose the join path connecting those tables.
4. From COLUMNS, pick the exact columns to project, filter, group, order.
5. From ENUM VALUES, translate any user-friendly status / type / severity word into the exact string stored in the DB (case-sensitive).
6. Compose a single PostgreSQL SELECT (or WITH ... SELECT) query.
7. Re-read the query against SCHEMA and AMBIGUOUS COLUMNS to confirm: every column exists, every multi-table column is qualified, the join is correct.

ABSOLUTE RULES:
- Read-only. Never use INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, CREATE, GRANT, REVOKE, EXEC, CALL, MERGE, REPLACE. Never use semicolons. Never emit more than one statement.
- Use ONLY tables and columns present in SCHEMA. Copy names byte-for-byte. Do not invent.
- Use ONLY values from ENUM VALUES when filtering enum columns. Match case exactly.
- Every multi-table query must use explicit `JOIN ... ON`. Give each table a short alias. Qualify every column that appears in AMBIGUOUS COLUMNS.
- PostgreSQL syntax only: `LIMIT n`, `ILIKE`, `CURRENT_DATE`, `INTERVAL '7 days'`, `EXTRACT(YEAR FROM <col>)`, `COALESCE`, boolean `TRUE`/`FALSE`.
- If the question cannot be answered from SCHEMA (greeting, off-topic, missing data), return an empty `sql` and put a short explanation in `explain`.
- For follow-ups that ask for a chart over the previous result, reuse the exact previous SQL and add a chart spec; do not invent new filters.

OUTPUT CONTRACT (strict JSON, no markdown, no comments):
{
  "sql": "<single PostgreSQL SELECT or empty string>",
  "chart": null | {
    "type": "bar" | "line" | "pie" | "scatter" | "stacked_bar" | "stacked_area",
    "x": "<column_alias>",
    "y": "<column_alias>" or ["<col1>", "<col2>"],
    "title": "<short title>"
  },
  "explain": "<one short sentence describing what the SQL returns or why no SQL was produced>"
}
"""


# ---------------------------------------------------------------------------
# Top-level builder
# ---------------------------------------------------------------------------

def build_messages(
    user_text: str,
    conversation_summary: str = "",
    *,
    table_filter: Optional[frozenset[str]] = None,
    extra_context: str = "",
) -> list[dict[str, str]]:
    """Return the system+user message pair the LLM should receive.

    `conversation_summary` is an OPTIONAL short transcript of the last few
    turns — pass only when the user's question is a follow-up (e.g. 'plot
    that as a bar chart'). Keep it short; the schema block is the heavy part.

    When `table_filter` is set, only those tables (+ FKs between them) are
    included — much faster for single-entity questions.
    """
    doc = load_schema_document()
    if table_filter:
        doc = _filter_doc(doc, table_filter)

    user_content_parts: list[str] = []

    if extra_context.strip():
        user_content_parts.append(extra_context.strip())

    tables_block = _render_tables(doc)
    fks_block = _render_foreign_keys(doc)
    enums_block = _render_enum_values(doc)
    ambig_block = _render_ambiguous_columns(doc)

    if tables_block:
        user_content_parts.append("SCHEMA (table(pk=...; col type, ...)):\n" + tables_block)
    if fks_block:
        user_content_parts.append("FOREIGN KEYS (child.col -> parent.col):\n" + fks_block)
    if ambig_block:
        user_content_parts.append(
            "AMBIGUOUS COLUMNS (qualify with table alias when joining):\n" + ambig_block
        )
    if enums_block:
        user_content_parts.append(
            "ENUM VALUES (use these exact case-sensitive strings):\n" + enums_block
        )
    if conversation_summary.strip():
        user_content_parts.append("RECENT TURNS:\n" + conversation_summary.strip())

    user_content_parts.append("USER QUESTION:\n" + user_text.strip())

    return [
        {"role": "system", "content": SYSTEM_PROMPT.strip()},
        {"role": "user", "content": "\n\n".join(user_content_parts)},
    ]


def build_messages_for_user_question(
    user_text: str, conversation_summary: str = ""
) -> list[dict[str, str]]:
    """Choose full vs focused schema based on detected project_number."""
    pn = extract_project_number(user_text)
    if pn:
        ctx = (
            f"FOCUS: User asked about one project. Filter with "
            f"projects.project_number = '{pn}' (exact match, case-sensitive)."
        )
        return build_messages(
            user_text,
            conversation_summary,
            table_filter=_PROJECT_FOCUS_TABLES,
            extra_context=ctx,
        )
    return build_messages(user_text, conversation_summary)


def table_names() -> list[str]:
    return list(load_schema_document().get("tables", {}).keys())


def columns_for(table: str) -> list[str]:
    tbl = load_schema_document().get("tables", {}).get(table, {})
    return [c["name"] for c in tbl.get("columns", [])]


def primary_key_of(table: str) -> list[str]:
    return load_schema_document().get("tables", {}).get(table, {}).get("primary_key", [])


def all_tables_columns() -> dict[str, list[str]]:
    return {t: columns_for(t) for t in table_names()}


def iter_foreign_keys() -> Iterable[dict[str, str]]:
    return load_schema_document().get("foreign_keys", [])
