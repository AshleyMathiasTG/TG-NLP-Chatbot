"""
LangGraph Node: Schema Fetch
Connects to PostgreSQL and retrieves live database schema.
"""
import logging
import time
from typing import Any, Dict, List, Tuple

from app.db_pool import safe_execute_schema_query

logger = logging.getLogger(__name__)

_SCHEMA_CACHE: Dict[str, Any] = {}
_SCHEMA_CACHE_TIMESTAMP = 0
_SCHEMA_CACHE_TTL = 300

# Fallback when DB is unavailable (Rosendin Electric schema)
FALLBACK_SCHEMA = {
    "regions": ["region_id", "region_code", "region_name", "city", "state", "country", "timezone", "is_active"],
    "cost_codes": ["cost_code_id", "code", "description", "category", "unit_of_measure", "is_active"],
    "material_categories": ["category_id", "category_name", "description", "parent_category_id"],
    "clients": ["client_id", "client_name", "industry", "contact_name", "contact_email", "contact_phone", "address", "city", "state", "region_id", "is_active"],
    "vendors": ["vendor_id", "vendor_name", "vendor_type", "trade_specialty", "contact_name", "contact_email", "contact_phone", "address", "city", "state", "region_id", "insurance_expiry", "insurance_amount", "is_approved", "performance_rating", "is_active"],
    "employees": ["employee_id", "employee_number", "first_name", "last_name", "email", "phone", "role", "department", "craft_type", "union_local", "hire_date", "termination_date", "hourly_rate", "salary", "employment_type", "region_id", "supervisor_id", "is_active"],
    "projects": ["project_id", "project_number", "project_name", "project_type", "client_id", "region_id", "status", "address", "city", "state", "planned_start", "planned_end", "actual_start", "actual_end", "estimated_value", "gross_sq_ft", "floors", "project_manager_id", "superintendent_id"],
    "contracts": ["contract_id", "project_id", "contract_number", "contract_type", "contract_value", "signed_date", "notice_to_proceed", "substantial_completion", "final_completion", "retainage_pct", "bonded", "bond_amount", "insurance_expiry", "status"],
    "change_orders": ["change_order_id", "project_id", "contract_id", "co_number", "description", "submitted_date", "approved_date", "status", "amount", "days_added", "co_type", "approved_by_id"],
    "employee_certifications": ["cert_id", "employee_id", "certification_name", "cert_type", "issuing_body", "issue_date", "expiry_date", "cert_number", "is_active"],
    "crews": ["crew_id", "crew_name", "project_id", "foreman_id", "craft_type", "crew_size", "start_date", "end_date", "shift", "is_active"],
    "crew_members": ["crew_member_id", "crew_id", "employee_id", "role", "start_date", "end_date"],
    "timesheets": ["timesheet_id", "employee_id", "project_id", "crew_id", "work_date", "regular_hours", "overtime_hours", "doubletime_hours", "cost_code_id", "cost_code_desc", "per_diem", "notes", "approved_by_id", "approved_date"],
    "install_rates": ["install_rate_id", "employee_id", "project_id", "crew_id", "work_date", "activity_code", "quantity_planned", "quantity_installed", "unit_of_measure", "install_rate", "hours_worked", "variance_pct", "notes"],
    "project_budget": ["budget_id", "project_id", "cost_code_id", "description", "budgeted_hours", "budgeted_cost", "actual_hours", "actual_cost", "committed_cost", "percent_complete", "forecast_at_completion"],
    "purchase_orders": ["po_id", "po_number", "project_id", "vendor_id", "cost_code_id", "description", "issue_date", "required_date", "po_amount", "received_amount", "status", "delivery_address", "created_by_id"],
    "invoices": ["invoice_id", "invoice_number", "project_id", "vendor_id", "po_id", "invoice_type", "invoice_date", "due_date", "amount", "tax_amount", "retainage_held", "net_amount", "status", "paid_date", "payment_method"],
    "subcontracts": ["subcontract_id", "subcontract_number", "project_id", "vendor_id", "scope_of_work", "trade", "contract_value", "executed_date", "start_date", "end_date", "retainage_pct", "amount_billed", "amount_paid", "status", "performance_rating"],
    "materials": ["material_id", "part_number", "description", "category_id", "manufacturer", "unit_of_measure", "unit_cost", "lead_time_days", "preferred_vendor_id", "is_active"],
    "inventory": ["inventory_id", "material_id", "region_id", "warehouse_location", "quantity_on_hand", "quantity_reserved", "quantity_on_order", "reorder_point", "reorder_quantity", "last_counted_date"],
    "material_requisitions": ["requisition_id", "req_number", "project_id", "material_id", "requested_by_id", "request_date", "required_date", "quantity_requested", "quantity_issued", "unit_cost", "total_cost", "status", "po_id", "notes"],
    "safety_incidents": ["incident_id", "incident_number", "project_id", "incident_date", "incident_time", "incident_type", "severity", "description", "location_on_site", "involved_employee_id", "reported_by_id", "body_part_affected", "root_cause", "corrective_action", "days_lost", "osha_recordable", "osha_case_number", "investigation_complete"],
    "safety_certifications": ["safety_cert_id", "employee_id", "certification_name", "cert_type", "issuing_body", "issue_date", "expiry_date", "cert_number", "status"],
    "toolbox_talks": ["talk_id", "project_id", "talk_date", "topic", "conducted_by_id", "attendee_count", "duration_minutes", "notes"],
    "inspection_records": ["inspection_id", "project_id", "inspection_date", "inspection_type", "inspector_id", "external_inspector", "area_inspected", "result", "deficiencies_found", "deficiency_notes", "reinspection_date"],
    "equipment": ["equipment_id", "asset_tag", "equipment_name", "equipment_type", "make", "model", "serial_number", "year", "purchase_date", "purchase_cost", "current_value", "status", "region_id", "last_maintenance_date", "next_maintenance_date", "calibration_expiry", "notes"],
    "equipment_assignments": ["assignment_id", "equipment_id", "project_id", "assigned_to_id", "assigned_date", "return_date", "condition_out", "condition_in", "daily_rate", "total_cost", "notes"],
    "maintenance_records": ["maintenance_id", "equipment_id", "maintenance_date", "maintenance_type", "performed_by", "vendor_id", "description", "parts_replaced", "cost", "hours_out_of_service", "next_maintenance_date"],
    "bim_models": ["bim_id", "project_id", "model_name", "discipline", "model_version", "software", "file_name", "file_size_mb", "clash_count", "resolved_clashes", "created_by_id", "last_updated", "status"],
    "prefab_assemblies": ["assembly_id", "project_id", "bim_id", "assembly_number", "assembly_name", "assembly_type", "quantity", "estimated_hours", "actual_hours", "material_cost", "labor_cost", "status", "fabrication_start", "fabrication_end", "ship_date", "install_date", "location_in_building"],
    "work_activities": ["activity_id", "project_id", "activity_code", "activity_name", "phase", "planned_start", "planned_finish", "actual_start", "actual_finish", "budgeted_hours", "actual_hours", "percent_complete", "predecessor_id", "cost_code_id", "status"],
    "productivity_logs": ["log_id", "project_id", "crew_id", "activity_id", "log_date", "crew_size", "hours_worked", "quantity_planned", "quantity_installed", "unit_of_measure", "install_rate", "weather_condition", "delay_hours", "delay_reason", "notes"],
    "rfis": ["rfi_id", "project_id", "rfi_number", "subject", "description", "submitted_by_id", "submitted_date", "required_by_date", "answered_date", "status", "cost_impact", "schedule_impact_days", "answer"],
    "submittals": ["submittal_id", "project_id", "submittal_number", "spec_section", "description", "vendor_id", "submitted_date", "required_by_date", "reviewed_date", "status", "reviewer_id", "notes"],
    "punchlist_items": ["item_id", "project_id", "item_number", "area", "description", "priority", "assigned_to_id", "identified_date", "due_date", "completed_date", "status", "verified_by_id", "cost_to_complete"],
    "project_documents": ["document_id", "project_id", "document_type", "document_name", "document_number", "revision", "prepared_by_id", "prepared_date", "approved_by_id", "approved_date", "status", "file_path", "notes"],
    "warranties": ["warranty_id", "project_id", "vendor_id", "warranty_type", "description", "equipment_covered", "start_date", "end_date", "warranty_value", "contact_name", "contact_phone", "contact_email", "status"],
}


# Columns considered "enum-like" — we'll fetch distinct values for prompting.
_ENUM_LIKE_NAMES = {
    "status", "incident_type", "severity", "priority", "result",
    "vendor_type", "trade", "trade_specialty", "industry", "shift",
    "employment_type", "co_type", "maintenance_type", "discipline",
    "weather_condition", "delay_reason", "assembly_type", "phase",
    "document_type", "warranty_type", "payment_method", "contract_type",
    "invoice_type", "category", "cert_type",
}
_MAX_DISTINCT = 25  # Don't include high-cardinality columns
_VAL_PREVIEW = 20   # Show at most this many values per column


def get_schema() -> Tuple[Dict[str, List[str]], str]:
    global _SCHEMA_CACHE, _SCHEMA_CACHE_TIMESTAMP

    current_time = time.time()
    if _SCHEMA_CACHE and current_time - _SCHEMA_CACHE_TIMESTAMP < _SCHEMA_CACHE_TTL:
        logger.info("Returning cached schema")
        return (
            _SCHEMA_CACHE.get("schema_dict", {}),
            _SCHEMA_CACHE.get("schema_str", ""),
        )

    try:
        logger.info("Fetching fresh schema from PostgreSQL")
        start_time = time.time()

        tables_sql = """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
              AND table_type = 'BASE TABLE'
            ORDER BY table_name
        """
        tables_result, error_msg = safe_execute_schema_query(tables_sql)
        if error_msg:
            logger.error("Error fetching tables: %s", error_msg)
            return _fallback()

        tables = [row[0] for row in tables_result]
        schema: Dict[str, List[str]] = {}
        column_types: Dict[str, Dict[str, str]] = {}

        columns_sql = """
            SELECT column_name, data_type, is_nullable, character_maximum_length
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name = %s
            ORDER BY ordinal_position
        """
        for table in tables:
            if not table or not isinstance(table, str):
                continue
            columns_result, col_error = safe_execute_schema_query(columns_sql, (table,))
            if col_error:
                logger.warning("Error fetching columns for %s: %s", table, col_error)
                schema[table] = []
                column_types[table] = {}
                continue
            schema[table] = [c[0] for c in columns_result]
            column_types[table] = {c[0]: c[1] for c in columns_result}

        # Gather distinct values for enum-like columns (status, severity, ...).
        distinct_values: Dict[str, Dict[str, List[str]]] = {}
        for table, cols in schema.items():
            for col in cols:
                if col not in _ENUM_LIKE_NAMES:
                    continue
                dtype = column_types.get(table, {}).get(col, "")
                if dtype not in ("character varying", "text", "character"):
                    continue
                # Use literal identifiers (introspected from information_schema, safe).
                q = (
                    f'SELECT DISTINCT "{col}" FROM "{table}" '
                    f'WHERE "{col}" IS NOT NULL '
                    f'ORDER BY 1 LIMIT {_MAX_DISTINCT + 1}'
                )
                rows, err = safe_execute_schema_query(q)
                if err or not rows:
                    continue
                if len(rows) > _MAX_DISTINCT:
                    continue
                vals = [str(r[0]) for r in rows if r[0] is not None]
                if vals:
                    distinct_values.setdefault(table, {})[col] = vals

        schema_str = _build_rich_schema_str(schema, column_types, distinct_values)
        _SCHEMA_CACHE = {
            "schema_dict": schema,
            "schema_str": schema_str,
            "column_types": column_types,
            "distinct_values": distinct_values,
        }
        _SCHEMA_CACHE_TIMESTAMP = current_time

        logger.info(
            "Retrieved schema for %s tables (%s enum cols) in %.2f seconds",
            len(tables),
            sum(len(v) for v in distinct_values.values()),
            time.time() - start_time,
        )
        return schema, schema_str

    except Exception as e:
        logger.error("Unexpected error fetching schema: %s", e)
        return _fallback()


def _build_rich_schema_str(
    schema: Dict[str, List[str]],
    column_types: Dict[str, Dict[str, str]],
    distinct_values: Dict[str, Dict[str, List[str]]],
) -> str:
    """Build a schema block including types and known values for enum columns."""
    table_lines = []
    for t, cols in schema.items():
        col_parts = []
        for c in cols:
            dtype = column_types.get(t, {}).get(c)
            col_parts.append(f"{c} {dtype}" if dtype else c)
        table_lines.append(f"{t}({', '.join(col_parts)})")
    schema_block = "\n".join(table_lines)

    if not distinct_values:
        return schema_block

    enum_lines = []
    for t, cols in distinct_values.items():
        for c, vals in cols.items():
            preview = ", ".join(repr(v) for v in vals[:_VAL_PREVIEW])
            enum_lines.append(f"- {t}.{c} IN ({preview})")
    if enum_lines:
        schema_block += (
            "\n\nKNOWN COLUMN VALUES (use these EXACT strings, case-sensitive):\n"
            + "\n".join(enum_lines)
        )
    return schema_block


def _fallback() -> Tuple[Dict[str, List[str]], str]:
    logger.warning("Database unavailable, returning fallback Rosendin schema")
    schema_str = "\n".join(f"{t}: {', '.join(cols)}" for t, cols in FALLBACK_SCHEMA.items())
    return FALLBACK_SCHEMA, schema_str


def get_column_types() -> Dict[str, Dict[str, str]]:
    if _SCHEMA_CACHE:
        return _SCHEMA_CACHE.get("column_types", {})
    return {}


def get_distinct_values() -> Dict[str, Dict[str, List[str]]]:
    if _SCHEMA_CACHE:
        return _SCHEMA_CACHE.get("distinct_values", {})
    return {}


def clear_schema_cache():
    global _SCHEMA_CACHE, _SCHEMA_CACHE_TIMESTAMP
    _SCHEMA_CACHE = {}
    _SCHEMA_CACHE_TIMESTAMP = 0
    logger.info("Schema cache cleared")


def schema_fetch_node(state: Dict[str, Any]) -> Dict[str, Any]:
    try:
        schema_dict, schema_str = get_schema()
        return {
            **state,
            "schema_dict": schema_dict,
            "schema_str": schema_str,
            "column_types": get_column_types(),
            "distinct_values": get_distinct_values(),
            "schema_fetch_success": True,
            "schema_fetch_error": None,
        }
    except Exception as e:
        logger.error("Schema fetch failed: %s", e)
        return {
            **state,
            "schema_dict": {},
            "schema_str": "",
            "column_types": {},
            "distinct_values": {},
            "schema_fetch_success": False,
            "schema_fetch_error": str(e),
        }
