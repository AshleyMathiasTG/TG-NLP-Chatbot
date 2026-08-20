"""
LangGraph Node: SQL Execution
Executes validated SQL queries against the PostgreSQL database using connection pooling.
"""
import re
import pandas as pd
from typing import Dict, Any, Tuple
import logging
from app.db_pool import safe_execute_query

logger = logging.getLogger(__name__)


_HINT_RE = re.compile(
    r'column\s+"(?P<bad>[^"]+)"\s+does not exist[\s\S]*?'
    r'Perhaps you meant to reference the column\s+"(?P<good>[^"]+)"',
    re.IGNORECASE,
)

# Catch "column X does not exist" even when PostgreSQL emits no HINT.
# Captures both `colname` and `alias.colname` forms.
_MISSING_COL_RE = re.compile(
    r'column\s+"?(?P<full>(?:(?P<alias>[A-Za-z_][A-Za-z0-9_]*)\.)?(?P<col>[A-Za-z_][A-Za-z0-9_]*))"?\s+does not exist',
    re.IGNORECASE,
)

_AMBIG_RE = re.compile(
    r'column reference\s+"(?P<col>[^"]+)"\s+is ambiguous',
    re.IGNORECASE,
)

# Common LLM-invented column names mapped to the real column. Per-table
# rules win over the generic fallback.
_COLUMN_SYNONYMS_BY_TABLE: dict[str, dict[str, str]] = {
    "materials": {
        "material_name": "description",
        "name": "description",
        "material": "description",
    },
    "subcontracts": {
        "subcontract_name": "subcontract_number",
        "name": "subcontract_number",
    },
    "purchase_orders": {
        "amount": "po_amount",
        "purchase_amount": "po_amount",
        "value": "po_amount",
    },
    "invoices": {
        "value": "amount",
        "total": "amount",
    },
    "projects": {
        "name": "project_name",
        "value": "contract_value",
    },
    "employees": {
        "name": "first_name",  # caller can request CONCAT separately
        "title": "role",
    },
    "vendors": {
        "name": "vendor_name",
    },
    "clients": {
        "name": "client_name",
    },
    "safety_incidents": {
        "safety_incident_id": "incident_id",
        "incident": "incident_id",
    },
    "work_activities": {
        "work_activity_id": "activity_id",
    },
    "toolbox_talks": {
        "toolbox_talk_id": "talk_id",
    },
    "inspection_records": {
        "inspection_record_id": "inspection_id",
    },
    "purchase_orders": {
        "purchase_order_id": "po_id",
    },
    "material_requisitions": {
        "material_requisition_id": "requisition_id",
    },
}

# Generic fallback: bad-col -> good-col when we don't know the table.
_COLUMN_SYNONYMS_GENERIC: dict[str, str] = {
    "material_name": "description",
    "subcontract_name": "subcontract_number",
    "amount_total": "amount",
    "safety_incident_id": "incident_id",
    "work_activity_id": "activity_id",
}


def _repair_sql_using_hint(sql: str, error_msg: str) -> Tuple[str, str]:
    """
    PostgreSQL errors like:
        column "amount" does not exist
        HINT:  Perhaps you meant to reference the column "purchase_orders.po_amount"
    let us auto-correct the SQL. Returns (new_sql, swap_description) if a fix
    was applied, otherwise ("", "").
    """
    if not error_msg:
        return "", ""
    m = _HINT_RE.search(error_msg)
    if not m:
        return "", ""
    bad = m.group("bad")
    good_full = m.group("good")  # e.g. "purchase_orders.po_amount" or just "col"
    good_col = good_full.split(".")[-1]

    if not bad or not good_col or bad == good_col:
        return "", ""

    pattern = re.compile(rf'\b{re.escape(bad)}\b')
    new_sql, n = pattern.subn(good_col, sql)
    if n == 0:
        return "", ""
    return new_sql, f"{bad} -> {good_col}"


def _repair_synonym_column(sql: str, error_msg: str) -> Tuple[str, str]:
    """
    Repair "column X does not exist" when PostgreSQL gives no HINT, by
    looking up X in a curated synonym map (per-table where possible).
    """
    if not error_msg:
        return "", ""
    m = _MISSING_COL_RE.search(error_msg)
    if not m:
        return "", ""
    bad_col = m.group("col")
    bad_alias = m.group("alias") or ""
    if not bad_col:
        return "", ""

    try:
        from app.relationships import WHITELIST_LOWER
    except Exception:
        WHITELIST_LOWER = {}

    # Resolve alias -> actual table (look at FROM/JOIN clauses).
    alias_to_table: dict[str, str] = {}
    for m2 in re.finditer(
        r'\b(?:FROM|JOIN)\s+([A-Za-z_][A-Za-z0-9_]*)'
        r'(?:\s+(?:AS\s+)?([A-Za-z_][A-Za-z0-9_]*))?',
        sql,
        flags=re.IGNORECASE,
    ):
        tbl = m2.group(1)
        al = m2.group(2) or ""
        if al and al.upper() in {
            "ON", "JOIN", "INNER", "LEFT", "RIGHT", "FULL", "OUTER", "CROSS",
            "LATERAL", "WHERE", "GROUP", "ORDER", "LIMIT", "OFFSET", "HAVING",
            "UNION", "INTERSECT", "EXCEPT", "AS", "USING",
        }:
            al = ""
        if al:
            alias_to_table[al.lower()] = tbl.lower()
        # The table name itself can act as its own qualifier.
        alias_to_table[tbl.lower()] = tbl.lower()

    # Determine the target table for the bad column.
    target_table = alias_to_table.get(bad_alias.lower()) if bad_alias else ""
    if not target_table:
        # Try every table referenced in the query; pick the one whose
        # synonym map contains this bad column.
        for tbl in alias_to_table.values():
            if bad_col.lower() in _COLUMN_SYNONYMS_BY_TABLE.get(tbl, {}):
                target_table = tbl
                break

    good_col = ""
    if target_table:
        good_col = _COLUMN_SYNONYMS_BY_TABLE.get(target_table, {}).get(bad_col.lower(), "")
    if not good_col:
        good_col = _COLUMN_SYNONYMS_GENERIC.get(bad_col.lower(), "")

    # Fallback: LLM often invents `<table_singular>_id` instead of the real PK
    # (e.g. safety_incident_id -> incident_id). Use whitelist first column.
    if not good_col and target_table:
        allowed = WHITELIST_LOWER.get(target_table, [])
        bad_lc = bad_col.lower()
        if bad_lc not in allowed and bad_lc.endswith("_id") and allowed:
            pk = allowed[0]
            if pk.endswith("_id") and pk != bad_lc:
                good_col = pk

    if not good_col:
        return "", ""

    # Sanity: make sure good_col actually exists in the schema for the table.
    if target_table and good_col not in WHITELIST_LOWER.get(target_table, []):
        return "", ""

    # Replace `<alias>.<bad>` or bare `<bad>` with the same alias + good col.
    if bad_alias:
        pattern = re.compile(
            rf'\b{re.escape(bad_alias)}\.{re.escape(bad_col)}\b'
        )
        replacement = f"{bad_alias}.{good_col}"
    else:
        pattern = re.compile(rf'\b{re.escape(bad_col)}\b')
        replacement = good_col
    new_sql, n = pattern.subn(replacement, sql)
    if n == 0:
        return "", ""
    return new_sql, f"synonym {bad_col} -> {good_col} (table={target_table or '?'}, x{n})"


def _repair_ambiguous_column(sql: str, error_msg: str) -> Tuple[str, str]:
    """
    Repair "column reference X is ambiguous" by prefixing every BARE
    (un-qualified) reference of X with the first table/alias in the FROM
    clause that contains the column.

    Uses the live schema (via app.relationships.WHITELIST_LOWER) to pick the
    correct table. Returns (new_sql, description) or ("", "").
    """
    if not error_msg:
        return "", ""
    m = _AMBIG_RE.search(error_msg)
    if not m:
        return "", ""
    col = m.group("col")
    if not col:
        return "", ""

    try:
        from app.relationships import WHITELIST_LOWER
    except Exception:
        return "", ""

    # Find tables referenced in the SQL (FROM + JOIN) and their aliases.
    # Pattern: FROM/JOIN <table> (AS? <alias>)?
    # The alias must NOT be followed by a SQL keyword (those tokens would
    # be the next clause, not the alias). A bare table name like
    # `FROM materials JOIN inventory ...` should yield (materials, "") and
    # (inventory, "") — not (materials, "JOIN") and (inventory, "ON").
    _SQL_KW = {
        "ON", "JOIN", "INNER", "LEFT", "RIGHT", "FULL", "OUTER", "CROSS",
        "LATERAL", "WHERE", "GROUP", "ORDER", "LIMIT", "OFFSET", "HAVING",
        "UNION", "INTERSECT", "EXCEPT", "AS", "USING",
    }
    refs = []
    pattern = re.compile(
        r'\b(?:FROM|JOIN)\s+([A-Za-z_][A-Za-z0-9_]*)'
        r'(?:\s+(?:AS\s+)?([A-Za-z_][A-Za-z0-9_]*))?',
        flags=re.IGNORECASE,
    )
    for m in pattern.finditer(sql):
        table = m.group(1)
        alias = m.group(2) or ""
        if alias and alias.upper() in _SQL_KW:
            alias = ""
        refs.append((table, alias))

    # Pick the first referenced table whose schema contains this column.
    col_lc = col.lower()
    chosen_qualifier = ""
    for table, alias in refs:
        cols = WHITELIST_LOWER.get(table.lower())
        if not cols or col_lc not in cols:
            continue
        chosen_qualifier = alias if alias else table
        break

    if not chosen_qualifier:
        return "", ""

    # Replace bare references of `col` with `qualifier.col`. A "bare" reference
    # is one NOT already prefixed by `<word>.`.
    pattern = re.compile(rf'(?<![A-Za-z0-9_\.]){re.escape(col)}\b')
    new_sql, n = pattern.subn(f"{chosen_qualifier}.{col}", sql)
    if n == 0:
        return "", ""
    return new_sql, f"qualify ambiguous {col} -> {chosen_qualifier}.{col} (x{n})"


def exec_query(sql: str) -> Tuple[pd.DataFrame, str, str]:
    """
    Execute SQL query and return (df, error, final_sql). If the database
    suggests a corrected column name in its HINT, we automatically repair
    the SQL and retry once.
    """
    try:
        rows, cols, error_msg = safe_execute_query(sql)

        if error_msg:
            # Try repair strategies — multiple rounds, since one fix can
            # uncover the next error (e.g. fix ambiguous col -> next error
            # is a missing col).
            current_sql = sql
            for _round in range(4):
                fired = False
                for repair_fn in (
                    _repair_sql_using_hint,    # PostgreSQL HINT
                    _repair_synonym_column,    # curated synonym map
                    _repair_ambiguous_column,  # qualify ambiguous refs
                ):
                    repaired_sql, swap = repair_fn(current_sql, error_msg)
                    if not repaired_sql:
                        continue
                    fired = True
                    logger.info("Auto-repaired SQL: %s", swap)
                    rows, cols, retry_err = safe_execute_query(repaired_sql)
                    if not retry_err:
                        df = pd.DataFrame(rows, columns=cols)
                        logger.info(
                            "Auto-repair (%s) succeeded, returned %d rows",
                            swap, len(df),
                        )
                        return df, "", repaired_sql
                    logger.warning(
                        "Auto-repair attempted (%s) but still failed: %s",
                        swap, retry_err,
                    )
                    current_sql = repaired_sql
                    error_msg = retry_err
                    break  # restart strategy list on the new error
                if not fired:
                    break

            logger.error(f"Database error executing query: {error_msg}")
            return pd.DataFrame(), error_msg, current_sql

        df = pd.DataFrame(rows, columns=cols)
        logger.info(f"Executed query successfully, returned {len(df)} rows")
        return df, "", sql

    except Exception as e:
        logger.error(f"Unexpected error executing query: {e}")
        return pd.DataFrame(), str(e), sql

def sql_execution_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph node function for SQL execution.
    
    Args:
        state: Current graph state
        
    Returns:
        Updated state with query results
    """
    sql = state.get("sql", "")
    
    if not sql:
        return {
            **state,
            "query_df": pd.DataFrame(),
            "sql_execution_success": False,
            "sql_execution_error": "No SQL query to execute"
        }
    
    df, error_msg, final_sql = exec_query(sql)

    if error_msg:
        return {
            **state,
            "query_df": pd.DataFrame(),
            "sql": final_sql,
            "sql_execution_success": False,
            "sql_execution_error": error_msg
        }
    else:
        preferred_language = state.get("preferred_language", None)
        if preferred_language == 'ar' and df is not None and not df.empty:
            results = df.to_dict('records')
            from app.langgraph_workflow import translate_column_names_to_arabic
            translated_results = translate_column_names_to_arabic(results)

            if translated_results:
                df = pd.DataFrame(translated_results)
                logger.info("Translated DataFrame to Arabic in SQL execution")

        return {
            **state,
            "query_df": df,
            "sql": final_sql,
            "sql_execution_success": True,
            "sql_execution_error": None
        }
