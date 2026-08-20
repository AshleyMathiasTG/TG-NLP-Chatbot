"""
One-shot schema introspector. Dumps the live PostgreSQL schema in two forms:
  1. A compact JSON used by the prompt builder at runtime (data/schema_reference.json).
  2. A human-readable Markdown reference (data/SCHEMA_REFERENCE.md).
Run this whenever the schema changes (e.g. after a migration).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

# Make `app.*` and `nodes.*` importable when invoked directly.
THIS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(THIS_DIR))
os.chdir(THIS_DIR)

from dotenv import load_dotenv  # noqa: E402

load_dotenv()

from app.db_pool import safe_execute_query  # noqa: E402

OUT_DIR = THIS_DIR / "data"
OUT_DIR.mkdir(parents=True, exist_ok=True)

JSON_PATH = OUT_DIR / "schema_reference.json"
MD_PATH = OUT_DIR / "SCHEMA_REFERENCE.md"


def _fetch_all(sql: str, params: tuple | None = None) -> list[tuple]:
    rows, _cols, err = safe_execute_query(sql, params)
    if err:
        raise RuntimeError(f"DB query failed: {err}")
    return rows


def fetch_tables() -> list[str]:
    rows = _fetch_all(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
        ORDER BY table_name
        """
    )
    return [r[0] for r in rows]


def fetch_columns(table: str) -> list[dict[str, Any]]:
    rows = _fetch_all(
        """
        SELECT column_name, data_type, is_nullable, character_maximum_length,
               numeric_precision, numeric_scale, column_default
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = %s
        ORDER BY ordinal_position
        """,
        (table,),
    )
    cols: list[dict[str, Any]] = []
    for name, dtype, nullable, char_len, num_prec, num_scale, default in rows:
        cols.append(
            {
                "name": name,
                "type": dtype,
                "nullable": nullable == "YES",
                "char_length": char_len,
                "numeric_precision": num_prec,
                "numeric_scale": num_scale,
                "default": default,
            }
        )
    return cols


def fetch_primary_keys() -> dict[str, list[str]]:
    rows = _fetch_all(
        """
        SELECT tc.table_name, kcu.column_name, kcu.ordinal_position
        FROM information_schema.table_constraints tc
        JOIN information_schema.key_column_usage kcu
          ON tc.constraint_name = kcu.constraint_name
         AND tc.table_schema = kcu.table_schema
        WHERE tc.table_schema = 'public'
          AND tc.constraint_type = 'PRIMARY KEY'
        ORDER BY tc.table_name, kcu.ordinal_position
        """
    )
    pks: dict[str, list[str]] = {}
    for table, col, _pos in rows:
        pks.setdefault(table, []).append(col)
    return pks


def fetch_foreign_keys() -> list[dict[str, str]]:
    rows = _fetch_all(
        """
        SELECT
            tc.table_name      AS child_table,
            kcu.column_name    AS child_column,
            ccu.table_name     AS parent_table,
            ccu.column_name    AS parent_column
        FROM information_schema.table_constraints tc
        JOIN information_schema.key_column_usage kcu
          ON tc.constraint_name = kcu.constraint_name
         AND tc.table_schema = kcu.table_schema
        JOIN information_schema.constraint_column_usage ccu
          ON ccu.constraint_name = tc.constraint_name
         AND ccu.table_schema = tc.table_schema
        WHERE tc.table_schema = 'public'
          AND tc.constraint_type = 'FOREIGN KEY'
        ORDER BY child_table, child_column
        """
    )
    return [
        {"child_table": ct, "child_column": cc, "parent_table": pt, "parent_column": pc}
        for ct, cc, pt, pc in rows
    ]


def fetch_distinct_values_for_enum_columns(
    schema: dict[str, list[dict[str, Any]]],
    max_distinct: int = 25,
    enum_hint_names: set[str] | None = None,
) -> dict[str, dict[str, list[str]]]:
    """Capture distinct values for low-cardinality text columns that look
    like enums (status, type, severity, ...)."""
    enum_hint_names = enum_hint_names or {
        "status", "incident_type", "severity", "priority", "result",
        "vendor_type", "trade", "trade_specialty", "industry", "shift",
        "employment_type", "co_type", "maintenance_type", "discipline",
        "weather_condition", "delay_reason", "assembly_type", "phase",
        "document_type", "warranty_type", "payment_method", "contract_type",
        "invoice_type", "category", "cert_type",
    }
    out: dict[str, dict[str, list[str]]] = {}
    for table, cols in schema.items():
        for col in cols:
            name = col["name"]
            dtype = col["type"]
            if name not in enum_hint_names:
                continue
            if dtype not in ("character varying", "text", "character"):
                continue
            q = (
                f'SELECT DISTINCT "{name}" FROM "{table}" '
                f'WHERE "{name}" IS NOT NULL ORDER BY 1 LIMIT {max_distinct + 1}'
            )
            rows, _c, err = safe_execute_query(q)
            if err or not rows or len(rows) > max_distinct:
                continue
            vals = [str(r[0]) for r in rows if r[0] is not None]
            if vals:
                out.setdefault(table, {})[name] = vals
    return out


def fetch_row_counts(tables: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for table in tables:
        rows, _c, err = safe_execute_query(f'SELECT COUNT(*) FROM "{table}"')
        if err or not rows:
            continue
        counts[table] = int(rows[0][0] or 0)
    return counts


def _format_type(col: dict[str, Any]) -> str:
    """Render a Postgres data_type into a compact form for the prompt."""
    base = col["type"]
    if base == "character varying":
        return f"varchar({col['char_length']})" if col.get("char_length") else "varchar"
    if base == "numeric":
        if col.get("numeric_precision"):
            return f"numeric({col['numeric_precision']},{col.get('numeric_scale', 0)})"
        return "numeric"
    if base == "timestamp without time zone":
        return "timestamp"
    if base == "timestamp with time zone":
        return "timestamptz"
    return base


def build_documents() -> tuple[dict[str, Any], str]:
    tables = fetch_tables()
    columns_by_table = {t: fetch_columns(t) for t in tables}
    pks = fetch_primary_keys()
    fks = fetch_foreign_keys()
    enums = fetch_distinct_values_for_enum_columns(columns_by_table)
    counts = fetch_row_counts(tables)

    # Compact JSON for runtime use.
    runtime_doc: dict[str, Any] = {
        "tables": {
            t: {
                "primary_key": pks.get(t, []),
                "row_count": counts.get(t, 0),
                "columns": [
                    {"name": c["name"], "type": _format_type(c), "nullable": c["nullable"]}
                    for c in cols
                ],
            }
            for t, cols in columns_by_table.items()
        },
        "foreign_keys": fks,
        "enum_values": enums,
    }

    # Human-readable Markdown.
    lines: list[str] = []
    lines.append("# Rosendin Electric — Live Database Schema Reference")
    lines.append("")
    lines.append("Auto-generated from PostgreSQL `information_schema`. Do not edit by hand.")
    lines.append(f"Tables: **{len(tables)}**.")
    lines.append("")
    lines.append("## Tables")
    lines.append("")
    for t in tables:
        cols = columns_by_table[t]
        pk = pks.get(t, [])
        lines.append(f"### `{t}`  ({counts.get(t, 0):,} rows)")
        if pk:
            lines.append(f"- Primary key: `{', '.join(pk)}`")
        lines.append("")
        lines.append("| Column | Type | Nullable |")
        lines.append("|---|---|---|")
        for c in cols:
            lines.append(
                f"| `{c['name']}` | {_format_type(c)} | "
                f"{'YES' if c['nullable'] else 'NO'} |"
            )
        # Foreign keys originating from this table.
        out_fks = [fk for fk in fks if fk["child_table"] == t]
        if out_fks:
            lines.append("")
            lines.append("**Foreign keys:**")
            for fk in out_fks:
                lines.append(
                    f"- `{fk['child_column']}` -> "
                    f"`{fk['parent_table']}.{fk['parent_column']}`"
                )
        # Enum values discovered.
        if t in enums:
            lines.append("")
            lines.append("**Known column values:**")
            for col, vals in enums[t].items():
                preview = ", ".join(repr(v) for v in vals)
                lines.append(f"- `{col}` in ({preview})")
        lines.append("")

    return runtime_doc, "\n".join(lines)


def main() -> None:
    print("Introspecting live PostgreSQL schema...")
    doc, md = build_documents()
    JSON_PATH.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    MD_PATH.write_text(md, encoding="utf-8")
    print(f"Wrote {JSON_PATH}")
    print(f"Wrote {MD_PATH}")
    print(
        f"Tables: {len(doc['tables'])}, FKs: {len(doc['foreign_keys'])}, "
        f"enum columns: {sum(len(v) for v in doc['enum_values'].values())}"
    )


if __name__ == "__main__":
    main()
