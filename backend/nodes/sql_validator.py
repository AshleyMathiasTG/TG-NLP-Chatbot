"""
SQL safety + schema validator.

Rules enforced (in order):
  1. Non-empty.
  2. No DDL/DML/transaction keywords. No semicolons (single statement).
  3. Top-level statement must be SELECT or WITH ... SELECT.
  4. Every table referenced in FROM/JOIN must exist in the live schema.
  5. Every qualified column reference (`alias.col` or `table.col`) must
     resolve to a column that exists in the underlying table.
  6. Multi-table queries must contain an explicit JOIN ... ON or a
     qualified equality predicate linking the tables.

The validator is intentionally regex/sqlparse-based — it must work even when
`sqlglot` is not installed. It is conservative: if it cannot determine a
reference, it accepts (the database will surface any remaining error and the
auto-repair layer will try to fix it).
"""
from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Tuple

import sqlparse

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Forbidden keywords + multi-statement guard
# ---------------------------------------------------------------------------

_BLACKLIST_RE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|EXEC|EXECUTE|CALL|"
    r"GRANT|REVOKE|MERGE|REPLACE|VACUUM|ANALYZE|COPY|REINDEX|CLUSTER|"
    r"COMMIT|ROLLBACK|SAVEPOINT|BEGIN|END|LOCK|SET\s+ROLE|SET\s+SESSION)\b",
    re.IGNORECASE,
)

_SQL_KEYWORDS_NEVER_TABLE = {
    "SELECT", "WHERE", "GROUP", "ORDER", "HAVING", "LIMIT", "OFFSET",
    "UNION", "INTERSECT", "EXCEPT", "LATERAL", "ON", "USING", "AS",
    "INNER", "LEFT", "RIGHT", "FULL", "OUTER", "CROSS",
    "CURRENT_DATE", "CURRENT_TIME", "CURRENT_TIMESTAMP",
    "LOCALTIME", "LOCALTIMESTAMP", "NOW", "TODAY",
    "TRUE", "FALSE", "NULL", "INTERVAL",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _strip_string_literals_and_comments(sql: str) -> str:
    """Remove string literals and comments so blacklist scanning won't
    false-positive on words that appear inside quoted text."""
    out = sql
    out = re.sub(r"--.*$", " ", out, flags=re.MULTILINE)
    out = re.sub(r"/\*.*?\*/", " ", out, flags=re.DOTALL)
    out = re.sub(r"'(?:''|[^'])*'", "''", out)  # single-quoted strings
    out = re.sub(r'"(?:[^"])*"', '""', out)     # double-quoted identifiers
    return out


def _strip_function_from_clauses(sql: str) -> str:
    """Remove function calls that legitimately contain the FROM keyword
    (EXTRACT(YEAR FROM ...), TRIM(... FROM ...), SUBSTRING(... FROM ...))
    so the bare table-name regex below doesn't pick them up."""
    return re.sub(
        r"\b(EXTRACT|POSITION|TRIM|SUBSTRING|OVERLAY)\s*\([^)]*\)",
        " ",
        sql,
        flags=re.IGNORECASE,
    )


def _cte_names(sql: str) -> set[str]:
    """Return the set of CTE names introduced by WITH ... AS (...)."""
    cleaned = _strip_string_literals_and_comments(sql)
    if not cleaned.lstrip().upper().startswith("WITH"):
        return set()
    # Match `<name> AS (` allowing optional column list.
    pattern = re.compile(
        r"(?:^WITH|,)\s+(?:RECURSIVE\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*(?:\([^)]*\))?\s+AS\s*\(",
        re.IGNORECASE,
    )
    return {m.group(1) for m in pattern.finditer(cleaned)}


_TABLE_REF_TOKEN = re.compile(
    r"\b([A-Za-z_][A-Za-z0-9_]*)\s*(?:(?:AS\s+)?([A-Za-z_][A-Za-z0-9_]*))?",
    re.IGNORECASE,
)


def _split_from_list(segment: str) -> list[str]:
    """Split a FROM segment like `t1 a, t2 b, t3` into individual refs."""
    depth = 0
    parts: list[str] = []
    buf: list[str] = []
    for ch in segment:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        if ch == "," and depth == 0:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    if buf:
        parts.append("".join(buf))
    return [p.strip() for p in parts if p.strip()]


def _table_refs(sql: str) -> list[tuple[str, str]]:
    """Return [(table, alias), ...] for every FROM/JOIN reference,
    including comma-separated FROM lists."""
    cleaned = _strip_function_from_clauses(_strip_string_literals_and_comments(sql))

    out: list[tuple[str, str]] = []

    # Capture the FROM clause body up to the next major keyword.
    from_pattern = re.compile(
        r"\bFROM\s+(.+?)"
        r"(?=\b(?:WHERE|GROUP|HAVING|ORDER|LIMIT|OFFSET|UNION|INTERSECT|"
        r"EXCEPT|JOIN|INNER\s+JOIN|LEFT\s+JOIN|RIGHT\s+JOIN|FULL\s+JOIN|"
        r"CROSS\s+JOIN|RETURNING|FOR\s+UPDATE|;|$))",
        re.IGNORECASE | re.DOTALL,
    )
    for m in from_pattern.finditer(cleaned):
        for ref in _split_from_list(m.group(1)):
            tok = _TABLE_REF_TOKEN.match(ref)
            if not tok:
                continue
            table = tok.group(1)
            alias = tok.group(2) or ""
            if table.upper() in _SQL_KEYWORDS_NEVER_TABLE:
                continue
            if alias and alias.upper() in _SQL_KEYWORDS_NEVER_TABLE:
                alias = ""
            out.append((table, alias))

    # JOIN references.
    join_pattern = re.compile(
        r"\b(?:INNER\s+|LEFT\s+|RIGHT\s+|FULL\s+|CROSS\s+)?JOIN\s+"
        r"([A-Za-z_][A-Za-z0-9_]*)(?:\s+(?:AS\s+)?([A-Za-z_][A-Za-z0-9_]*))?",
        re.IGNORECASE,
    )
    for m in join_pattern.finditer(cleaned):
        table = m.group(1)
        alias = m.group(2) or ""
        if table.upper() in _SQL_KEYWORDS_NEVER_TABLE:
            continue
        if alias and alias.upper() in _SQL_KEYWORDS_NEVER_TABLE:
            alias = ""
        out.append((table, alias))

    return out


def _qualified_column_refs(sql: str) -> list[tuple[str, str]]:
    """Return [(qualifier, column), ...] for every `qualifier.col` reference.
    `qualifier` is either an alias defined in FROM/JOIN, or a table name.
    """
    cleaned = _strip_string_literals_and_comments(sql)
    pattern = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)\b")
    refs: list[tuple[str, str]] = []
    for m in pattern.finditer(cleaned):
        refs.append((m.group(1), m.group(2)))
    return refs


def _top_level_is_select(sql: str) -> bool:
    try:
        parsed = sqlparse.parse(sql)
    except Exception:  # noqa: BLE001
        parsed = []
    if parsed:
        root = parsed[0]
        for token in root.tokens:
            ttype = getattr(token, "ttype", None)
            if ttype is sqlparse.tokens.DML:
                return token.value.upper() == "SELECT"
            if ttype is sqlparse.tokens.Keyword and token.value.upper() == "WITH":
                return True
    head = sql.lstrip().upper()
    return head.startswith("SELECT") or head.startswith("WITH")


def _has_table_link(sql: str) -> bool:
    lower = sql.lower()
    if re.search(r"\bjoin\b", lower) and re.search(r"\bon\b", lower):
        return True
    if re.search(r"\bwhere\b", lower) and re.search(
        r"\b\w+\.\w+\s*=\s*\w+\.\w+\b", lower
    ):
        return True
    # USING(...) is also a valid linking syntax.
    if re.search(r"\busing\s*\(", lower):
        return True
    return False


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def validate_sql(sql: str, schema_dict: Dict[str, List[str]]) -> Tuple[bool, str]:
    """Validate a SQL string against the live schema. Returns (ok, reason)."""
    if not sql or not sql.strip():
        return False, "Empty SQL query"

    cleaned_for_blacklist = _strip_string_literals_and_comments(sql)

    # Reject semicolons + forbidden keywords.
    if ";" in cleaned_for_blacklist:
        return False, "Query must be a single statement (no ';')"
    if _BLACKLIST_RE.search(cleaned_for_blacklist):
        return False, "Query contains a disallowed keyword (read-only mode)"
    if not _top_level_is_select(sql):
        return False, "Only SELECT / WITH ... SELECT statements are allowed"

    schema_dict = schema_dict or {}
    schema_lower = {k.lower(): [c.lower() for c in v] for k, v in schema_dict.items()}
    cte_names_lower = {n.lower() for n in _cte_names(sql)}

    # 4. Every referenced table must exist (or be a CTE).
    refs = _table_refs(sql)
    alias_to_table: dict[str, str] = {}
    for table, alias in refs:
        tlow = table.lower()
        if tlow in cte_names_lower:
            alias_to_table[(alias or table).lower()] = tlow
            continue
        if tlow not in schema_lower:
            return False, f"Table '{table}' is not in the database schema"
        alias_to_table[(alias or table).lower()] = tlow

    # 5. Every qualified column reference must resolve to a real column.
    for qual, col in _qualified_column_refs(sql):
        target_table = alias_to_table.get(qual.lower())
        if target_table is None:
            # qualifier might be a CTE — accept (we don't track CTE columns).
            if qual.lower() in cte_names_lower:
                continue
            # qualifier might be a function (e.g. EXTRACT). Skip if not a real
            # alias/table; the DB will catch genuine errors.
            continue
        cols_for_table = schema_lower.get(target_table, [])
        if cols_for_table and col.lower() not in cols_for_table:
            return False, (
                f"Column '{col}' does not exist on '{target_table}' "
                f"(referenced as {qual}.{col})"
            )

    # 6. Multi-table queries must have explicit linking.
    real_tables = {t for t, _ in refs if t.lower() not in cte_names_lower}
    if len(real_tables) > 1 and not _has_table_link(sql):
        return False, (
            "Query references multiple tables without an explicit JOIN ... ON "
            "(or USING) clause linking them"
        )

    return True, ""


def sql_validator_node(state: Dict[str, Any]) -> Dict[str, Any]:
    sql = state.get("sql", "") or ""
    schema_dict = state.get("schema_dict", {}) or {}
    if not sql:
        return {
            **state,
            "sql_valid": False,
            "sql_validation_error": "No SQL query to validate",
        }
    ok, reason = validate_sql(sql, schema_dict)
    return {
        **state,
        "sql_valid": ok,
        "sql_validation_error": None if ok else reason,
    }


# ---------------------------------------------------------------------------
# Back-compat shims for older callers (kept tiny on purpose)
# ---------------------------------------------------------------------------

def contains_blacklist(sql: str) -> bool:
    """Legacy helper. True if the query contains a forbidden keyword or ';'."""
    cleaned = _strip_string_literals_and_comments(sql or "")
    return bool(";" in cleaned or _BLACKLIST_RE.search(cleaned))


def top_level_is_select(sql: str) -> bool:
    """Legacy helper."""
    return _top_level_is_select(sql or "")


def extract_identifiers(sql: str) -> List[str]:
    """Legacy helper. Returns table identifiers found in FROM/JOIN."""
    return [t for t, _ in _table_refs(sql or "")]
