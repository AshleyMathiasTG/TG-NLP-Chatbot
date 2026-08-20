# backend/app/relationships.py
"""
Authoritative relationship & whitelist mapping for Rosendin Electric (PostgreSQL).
"""

WHITELIST = {
    "regions": [
        "region_id", "region_code", "region_name", "city", "state", "country", "timezone", "is_active"
    ],
    "cost_codes": [
        "cost_code_id", "code", "description", "category", "unit_of_measure", "is_active"
    ],
    "material_categories": [
        "category_id", "category_name", "description", "parent_category_id"
    ],
    "clients": [
        "client_id", "client_name", "industry", "contact_name", "contact_email", "contact_phone",
        "address", "city", "state", "region_id", "is_active"
    ],
    "vendors": [
        "vendor_id", "vendor_name", "vendor_type", "trade_specialty", "contact_name", "contact_email",
        "contact_phone", "address", "city", "state", "region_id", "insurance_expiry", "insurance_amount",
        "is_approved", "performance_rating", "is_active"
    ],
    "employees": [
        "employee_id", "employee_number", "first_name", "last_name", "email", "phone", "role",
        "department", "craft_type", "union_local", "hire_date", "termination_date", "hourly_rate",
        "salary", "employment_type", "region_id", "supervisor_id", "is_active"
    ],
    "projects": [
        "project_id", "project_number", "project_name", "project_type", "client_id", "region_id",
        "status", "address", "city", "state", "planned_start", "planned_end", "actual_start",
        "actual_end", "estimated_value", "gross_sq_ft", "floors", "project_manager_id", "superintendent_id"
    ],
    "contracts": [
        "contract_id", "project_id", "contract_number", "contract_type", "contract_value", "signed_date",
        "notice_to_proceed", "substantial_completion", "final_completion", "retainage_pct", "bonded",
        "bond_amount", "insurance_expiry", "status"
    ],
    "change_orders": [
        "change_order_id", "project_id", "contract_id", "co_number", "description", "submitted_date",
        "approved_date", "status", "amount", "days_added", "co_type", "approved_by_id"
    ],
    "employee_certifications": [
        "cert_id", "employee_id", "certification_name", "cert_type", "issuing_body",
        "issue_date", "expiry_date", "cert_number", "is_active"
    ],
    "crews": [
        "crew_id", "crew_name", "project_id", "foreman_id", "craft_type", "crew_size",
        "start_date", "end_date", "shift", "is_active"
    ],
    "crew_members": [
        "crew_member_id", "crew_id", "employee_id", "role", "start_date", "end_date"
    ],
    "timesheets": [
        "timesheet_id", "employee_id", "project_id", "crew_id", "work_date", "regular_hours",
        "overtime_hours", "doubletime_hours", "cost_code_id", "cost_code_desc", "per_diem",
        "notes", "approved_by_id", "approved_date"
    ],
    "install_rates": [
        "install_rate_id", "employee_id", "project_id", "crew_id", "work_date", "activity_code",
        "quantity_planned", "quantity_installed", "unit_of_measure", "install_rate",
        "hours_worked", "variance_pct", "notes"
    ],
    "project_budget": [
        "budget_id", "project_id", "cost_code_id", "description", "budgeted_hours", "budgeted_cost",
        "actual_hours", "actual_cost", "committed_cost", "percent_complete", "forecast_at_completion"
    ],
    "purchase_orders": [
        "po_id", "po_number", "project_id", "vendor_id", "cost_code_id", "description", "issue_date",
        "required_date", "po_amount", "received_amount", "status", "delivery_address", "created_by_id"
    ],
    "invoices": [
        "invoice_id", "invoice_number", "project_id", "vendor_id", "po_id", "invoice_type",
        "invoice_date", "due_date", "amount", "tax_amount", "retainage_held", "net_amount",
        "status", "paid_date", "payment_method"
    ],
    "subcontracts": [
        "subcontract_id", "subcontract_number", "project_id", "vendor_id", "scope_of_work", "trade",
        "contract_value", "executed_date", "start_date", "end_date", "retainage_pct",
        "amount_billed", "amount_paid", "status", "performance_rating"
    ],
    "materials": [
        "material_id", "part_number", "description", "category_id", "manufacturer", "unit_of_measure",
        "unit_cost", "lead_time_days", "preferred_vendor_id", "is_active"
    ],
    "inventory": [
        "inventory_id", "material_id", "region_id", "warehouse_location", "quantity_on_hand",
        "quantity_reserved", "quantity_on_order", "reorder_point", "reorder_quantity", "last_counted_date"
    ],
    "material_requisitions": [
        "requisition_id", "req_number", "project_id", "material_id", "requested_by_id", "request_date",
        "required_date", "quantity_requested", "quantity_issued", "unit_cost", "total_cost",
        "status", "po_id", "notes"
    ],
    "safety_incidents": [
        "incident_id", "incident_number", "project_id", "incident_date", "incident_time",
        "incident_type", "severity", "description", "location_on_site", "involved_employee_id",
        "reported_by_id", "body_part_affected", "root_cause", "corrective_action", "days_lost",
        "osha_recordable", "osha_case_number", "investigation_complete"
    ],
    "safety_certifications": [
        "safety_cert_id", "employee_id", "certification_name", "cert_type", "issuing_body",
        "issue_date", "expiry_date", "cert_number", "status"
    ],
    "toolbox_talks": [
        "talk_id", "project_id", "talk_date", "topic", "conducted_by_id", "attendee_count",
        "duration_minutes", "notes"
    ],
    "inspection_records": [
        "inspection_id", "project_id", "inspection_date", "inspection_type", "inspector_id",
        "external_inspector", "area_inspected", "result", "deficiencies_found", "deficiency_notes",
        "reinspection_date"
    ],
    "equipment": [
        "equipment_id", "asset_tag", "equipment_name", "equipment_type", "make", "model",
        "serial_number", "year", "purchase_date", "purchase_cost", "current_value", "status",
        "region_id", "last_maintenance_date", "next_maintenance_date", "calibration_expiry", "notes"
    ],
    "equipment_assignments": [
        "assignment_id", "equipment_id", "project_id", "assigned_to_id", "assigned_date",
        "return_date", "condition_out", "condition_in", "daily_rate", "total_cost", "notes"
    ],
    "maintenance_records": [
        "maintenance_id", "equipment_id", "maintenance_date", "maintenance_type", "performed_by",
        "vendor_id", "description", "parts_replaced", "cost", "hours_out_of_service",
        "next_maintenance_date"
    ],
    "bim_models": [
        "bim_id", "project_id", "model_name", "discipline", "model_version", "software",
        "file_name", "file_size_mb", "clash_count", "resolved_clashes", "created_by_id",
        "last_updated", "status"
    ],
    "prefab_assemblies": [
        "assembly_id", "project_id", "bim_id", "assembly_number", "assembly_name", "assembly_type",
        "quantity", "estimated_hours", "actual_hours", "material_cost", "labor_cost", "status",
        "fabrication_start", "fabrication_end", "ship_date", "install_date", "location_in_building"
    ],
    "work_activities": [
        "activity_id", "project_id", "activity_code", "activity_name", "phase", "planned_start",
        "planned_finish", "actual_start", "actual_finish", "budgeted_hours", "actual_hours",
        "percent_complete", "predecessor_id", "cost_code_id", "status"
    ],
    "productivity_logs": [
        "log_id", "project_id", "crew_id", "activity_id", "log_date", "crew_size", "hours_worked",
        "quantity_planned", "quantity_installed", "unit_of_measure", "install_rate",
        "weather_condition", "delay_hours", "delay_reason", "notes"
    ],
    "rfis": [
        "rfi_id", "project_id", "rfi_number", "subject", "description", "submitted_by_id",
        "submitted_date", "required_by_date", "answered_date", "status", "cost_impact",
        "schedule_impact_days", "answer"
    ],
    "submittals": [
        "submittal_id", "project_id", "submittal_number", "spec_section", "description", "vendor_id",
        "submitted_date", "required_by_date", "reviewed_date", "status", "reviewer_id", "notes"
    ],
    "punchlist_items": [
        "item_id", "project_id", "item_number", "area", "description", "priority", "assigned_to_id",
        "identified_date", "due_date", "completed_date", "status", "verified_by_id", "cost_to_complete"
    ],
    "project_documents": [
        "document_id", "project_id", "document_type", "document_name", "document_number", "revision",
        "prepared_by_id", "prepared_date", "approved_by_id", "approved_date", "status", "file_path", "notes"
    ],
    "warranties": [
        "warranty_id", "project_id", "vendor_id", "warranty_type", "description", "equipment_covered",
        "start_date", "end_date", "warranty_value", "contact_name", "contact_phone", "contact_email", "status"
    ],
}

FK_MAP = {
    ("material_categories", "parent_category_id"): ("material_categories", "category_id"),
    ("clients", "region_id"): ("regions", "region_id"),
    ("vendors", "region_id"): ("regions", "region_id"),
    ("employees", "region_id"): ("regions", "region_id"),
    ("employees", "supervisor_id"): ("employees", "employee_id"),
    ("projects", "client_id"): ("clients", "client_id"),
    ("projects", "region_id"): ("regions", "region_id"),
    ("projects", "project_manager_id"): ("employees", "employee_id"),
    ("projects", "superintendent_id"): ("employees", "employee_id"),
    ("contracts", "project_id"): ("projects", "project_id"),
    ("change_orders", "project_id"): ("projects", "project_id"),
    ("change_orders", "contract_id"): ("contracts", "contract_id"),
    ("change_orders", "approved_by_id"): ("employees", "employee_id"),
    ("employee_certifications", "employee_id"): ("employees", "employee_id"),
    ("crews", "project_id"): ("projects", "project_id"),
    ("crews", "foreman_id"): ("employees", "employee_id"),
    ("crew_members", "crew_id"): ("crews", "crew_id"),
    ("crew_members", "employee_id"): ("employees", "employee_id"),
    ("timesheets", "employee_id"): ("employees", "employee_id"),
    ("timesheets", "project_id"): ("projects", "project_id"),
    ("timesheets", "crew_id"): ("crews", "crew_id"),
    ("timesheets", "cost_code_id"): ("cost_codes", "cost_code_id"),
    ("timesheets", "approved_by_id"): ("employees", "employee_id"),
    ("install_rates", "employee_id"): ("employees", "employee_id"),
    ("install_rates", "project_id"): ("projects", "project_id"),
    ("install_rates", "crew_id"): ("crews", "crew_id"),
    ("project_budget", "project_id"): ("projects", "project_id"),
    ("project_budget", "cost_code_id"): ("cost_codes", "cost_code_id"),
    ("purchase_orders", "project_id"): ("projects", "project_id"),
    ("purchase_orders", "vendor_id"): ("vendors", "vendor_id"),
    ("purchase_orders", "cost_code_id"): ("cost_codes", "cost_code_id"),
    ("purchase_orders", "created_by_id"): ("employees", "employee_id"),
    ("invoices", "project_id"): ("projects", "project_id"),
    ("invoices", "vendor_id"): ("vendors", "vendor_id"),
    ("invoices", "po_id"): ("purchase_orders", "po_id"),
    ("subcontracts", "project_id"): ("projects", "project_id"),
    ("subcontracts", "vendor_id"): ("vendors", "vendor_id"),
    ("materials", "category_id"): ("material_categories", "category_id"),
    ("materials", "preferred_vendor_id"): ("vendors", "vendor_id"),
    ("inventory", "material_id"): ("materials", "material_id"),
    ("inventory", "region_id"): ("regions", "region_id"),
    ("material_requisitions", "project_id"): ("projects", "project_id"),
    ("material_requisitions", "material_id"): ("materials", "material_id"),
    ("material_requisitions", "requested_by_id"): ("employees", "employee_id"),
    ("material_requisitions", "po_id"): ("purchase_orders", "po_id"),
    ("safety_incidents", "project_id"): ("projects", "project_id"),
    ("safety_incidents", "involved_employee_id"): ("employees", "employee_id"),
    ("safety_incidents", "reported_by_id"): ("employees", "employee_id"),
    ("safety_certifications", "employee_id"): ("employees", "employee_id"),
    ("toolbox_talks", "project_id"): ("projects", "project_id"),
    ("toolbox_talks", "conducted_by_id"): ("employees", "employee_id"),
    ("inspection_records", "project_id"): ("projects", "project_id"),
    ("inspection_records", "inspector_id"): ("employees", "employee_id"),
    ("equipment", "region_id"): ("regions", "region_id"),
    ("equipment_assignments", "equipment_id"): ("equipment", "equipment_id"),
    ("equipment_assignments", "project_id"): ("projects", "project_id"),
    ("equipment_assignments", "assigned_to_id"): ("employees", "employee_id"),
    ("maintenance_records", "equipment_id"): ("equipment", "equipment_id"),
    ("maintenance_records", "vendor_id"): ("vendors", "vendor_id"),
    ("bim_models", "project_id"): ("projects", "project_id"),
    ("bim_models", "created_by_id"): ("employees", "employee_id"),
    ("prefab_assemblies", "project_id"): ("projects", "project_id"),
    ("prefab_assemblies", "bim_id"): ("bim_models", "bim_id"),
    ("work_activities", "project_id"): ("projects", "project_id"),
    ("work_activities", "predecessor_id"): ("work_activities", "activity_id"),
    ("work_activities", "cost_code_id"): ("cost_codes", "cost_code_id"),
    ("productivity_logs", "project_id"): ("projects", "project_id"),
    ("productivity_logs", "crew_id"): ("crews", "crew_id"),
    ("productivity_logs", "activity_id"): ("work_activities", "activity_id"),
    ("rfis", "project_id"): ("projects", "project_id"),
    ("rfis", "submitted_by_id"): ("employees", "employee_id"),
    ("submittals", "project_id"): ("projects", "project_id"),
    ("submittals", "vendor_id"): ("vendors", "vendor_id"),
    ("submittals", "reviewer_id"): ("employees", "employee_id"),
    ("punchlist_items", "project_id"): ("projects", "project_id"),
    ("punchlist_items", "assigned_to_id"): ("employees", "employee_id"),
    ("punchlist_items", "verified_by_id"): ("employees", "employee_id"),
    ("project_documents", "project_id"): ("projects", "project_id"),
    ("project_documents", "prepared_by_id"): ("employees", "employee_id"),
    ("project_documents", "approved_by_id"): ("employees", "employee_id"),
    ("warranties", "project_id"): ("projects", "project_id"),
    ("warranties", "vendor_id"): ("vendors", "vendor_id"),
}

WHITELIST_LOWER = {t.lower(): [c.lower() for c in cols] for t, cols in WHITELIST.items()}
FK_MAP_LOWER = {
    (t.lower(), c.lower()): (pt.lower(), pc.lower())
    for (t, c), (pt, pc) in FK_MAP.items()
}


# Business / domain glossary: maps casual phrases users type to the concrete
# column the LLM should target. Keep this small and unambiguous.
BUSINESS_GLOSSARY: dict[str, str] = {
    # Materials & inventory
    "material name": "materials.description (NOT materials.material_name — that column does not exist)",
    "material description": "materials.description",
    "part number": "materials.part_number",
    "low stock / below reorder": "inventory.quantity_on_hand < inventory.reorder_point",
    "stock on hand": "inventory.quantity_on_hand",
    "reorder point": "inventory.reorder_point",
    # Purchase orders
    "po amount / po value": "purchase_orders.po_amount",
    "po number": "purchase_orders.po_number",
    # Subcontracts
    "subcontract name / number": "subcontracts.subcontract_number (there is NO subcontract_name)",
    "subcontract value": "subcontracts.contract_value",
    # Projects
    "project name": "projects.project_name",
    "project value / contract value": "projects.contract_value",
    # Employees
    "employee name": "employees.first_name || ' ' || employees.last_name",
    "employee role / title": "employees.role",
    "craft / trade": "employees.craft_type",
    # Safety
    "incident date": "safety_incidents.incident_date",
    "incident severity": "safety_incidents.severity",
    "safety incident id / count incidents": "safety_incidents.incident_id (NOT safety_incident_id)",
    "osha recordable / osha-recordable": "safety_incidents.osha_recordable = TRUE",
    # Time
    "this year": "EXTRACT(YEAR FROM <date_col>) = EXTRACT(YEAR FROM CURRENT_DATE)",
    "last 30 days": "<date_col> >= CURRENT_DATE - INTERVAL '30 days'",
}


def get_shared_columns(schema_dict: dict[str, list[str]] | None = None) -> dict[str, list[str]]:
    """Return columns that appear in more than one table -> the list of
    tables containing them. Used to warn the LLM about ambiguous references.

    If `schema_dict` is supplied (preferred — live schema), it's used as the
    source of truth. Otherwise falls back to the static WHITELIST.
    """
    src = schema_dict if schema_dict else WHITELIST
    inverse: dict[str, list[str]] = {}
    for tbl, cols in src.items():
        # Ignore the synthetic _preferred_language marker that gets stuffed in.
        if tbl.startswith("_"):
            continue
        for col in cols:
            inverse.setdefault(col, []).append(tbl)
    return {col: sorted(tbls) for col, tbls in inverse.items() if len(tbls) > 1}


def format_ambiguous_columns_for_prompt(
    schema_dict: dict[str, list[str]] | None = None,
    limit: int = 60,
) -> str:
    """Format the shared-columns dictionary as a prompt block, sorted by
    how many tables share the column (worst offenders first)."""
    shared = get_shared_columns(schema_dict)
    if not shared:
        return ""
    # Sort: most-shared columns first, then alphabetical.
    items = sorted(shared.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:limit]
    lines = [
        "AMBIGUOUS COLUMNS (these names exist in multiple tables — you MUST",
        "qualify them with a table or alias when JOIN-ing, e.g. m.material_id):",
    ]
    for col, tbls in items:
        lines.append(f"  {col}: {', '.join(tbls)}")
    return "\n".join(lines)


def format_join_paths_for_prompt(limit_per_pair: int = 1) -> str:
    """Render the FK_MAP as ready-to-paste JOIN ... ON snippets, grouped
    by parent table so the LLM can quickly find the right path.
    """
    by_parent: dict[str, list[tuple[str, str, str, str]]] = {}
    for (child, child_col), (parent, parent_col) in FK_MAP.items():
        by_parent.setdefault(parent, []).append((child, child_col, parent, parent_col))

    lines = ["JOIN PATHS (foreign keys — use these exact ON clauses):"]
    for parent in sorted(by_parent):
        edges = by_parent[parent]
        for child, child_col, p, parent_col in sorted(edges):
            lines.append(
                f"  {child} JOIN {p} ON {child}.{child_col} = {p}.{parent_col}"
            )
    return "\n".join(lines)


def format_business_glossary_for_prompt() -> str:
    if not BUSINESS_GLOSSARY:
        return ""
    lines = ["BUSINESS GLOSSARY (map user phrasing -> exact column / pattern):"]
    for phrase, target in BUSINESS_GLOSSARY.items():
        lines.append(f"  '{phrase}' -> {target}")
    return "\n".join(lines)


def format_primary_keys_for_prompt() -> str:
    """Tables whose PK name does not match the usual `<table>_id` pattern."""
    hints = []
    for table, cols in sorted(WHITELIST.items()):
        if not cols:
            continue
        pk = cols[0]
        # Flag when PK is not the naive guess from the table name.
        naive = table.rstrip("s") + "_id" if table.endswith("s") else table + "_id"
        if pk.lower() != naive.lower() and pk.lower() != f"{table}_id".lower():
            hints.append(f"  {table}: {pk} (NOT {naive})")
    if not hints:
        return ""
    lines = [
        "PRIMARY KEY COLUMNS (use for COUNT(*) or COUNT(pk) — never invent names):",
    ]
    lines.extend(hints)
    return "\n".join(lines)


def format_relationships_for_prompt():
    """Backward-compatible: returns flat `child.col -> parent.col` list plus
    the richer JOIN PATHS block (the SQL prompt now consumes both)."""
    flat = "\n".join(
        f"{child}.{child_col} -> {parent}.{parent_col}"
        for (child, child_col), (parent, parent_col) in FK_MAP.items()
    )
    return flat + "\n\n" + format_join_paths_for_prompt()


def format_schema_limitations_for_prompt():
    return """SCHEMA LIMITATIONS (Rosendin Electric — PostgreSQL):
- Use PostgreSQL syntax: LIMIT, ILIKE, CURRENT_DATE, INTERVAL '7 days', COALESCE, boolean TRUE/FALSE.
- Table names are lowercase (e.g. projects, employees, safety_incidents). Quote only if needed.
- projects is the central hub: most operational tables link via project_id.
- employees.supervisor_id is self-referential; use aliases when joining supervisor and subordinate.
- inventory is warehouse stock by region (material_id + region_id), NOT per-project stock.
- project_budget tracks budget vs actual by project and cost_code_id.
- timesheets and install_rates are labor/productivity at project level.
- equipment_assignments links equipment to projects; maintenance_records links to equipment.
- For "low inventory": compare inventory.quantity_on_hand to inventory.reorder_point
  e.g.  SELECT m.material_id, m.description, i.quantity_on_hand, i.reorder_point
        FROM materials m JOIN inventory i ON m.material_id = i.material_id
        WHERE i.quantity_on_hand < i.reorder_point.
- For chart follow-ups ("plot those five", "bar chart for same data"): REUSE the exact SQL from the previous turn.
- Multi-table queries MUST use explicit JOIN ... ON. Never reference multiple tables without linking them.
- When two tables share a column name (see AMBIGUOUS COLUMNS), every reference to that column MUST be
  prefixed with a table alias. Example: SELECT m.material_id, i.quantity_on_hand FROM materials m JOIN inventory i ON m.material_id = i.material_id."""
