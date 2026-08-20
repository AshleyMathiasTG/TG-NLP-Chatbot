-- ================================================================
-- Rosendin Electric — PostgreSQL Schema
-- 37 tables for projects, employees, materials, safety, equipment.
-- Run this BEFORE rosendin_seed.sql.
-- ================================================================

BEGIN;

-- ---------- drop in reverse dependency order (idempotent) ----------
DROP TABLE IF EXISTS warranties             CASCADE;
DROP TABLE IF EXISTS project_documents      CASCADE;
DROP TABLE IF EXISTS punchlist_items        CASCADE;
DROP TABLE IF EXISTS submittals             CASCADE;
DROP TABLE IF EXISTS rfis                   CASCADE;
DROP TABLE IF EXISTS productivity_logs      CASCADE;
DROP TABLE IF EXISTS work_activities        CASCADE;
DROP TABLE IF EXISTS prefab_assemblies      CASCADE;
DROP TABLE IF EXISTS bim_models             CASCADE;
DROP TABLE IF EXISTS maintenance_records    CASCADE;
DROP TABLE IF EXISTS equipment_assignments  CASCADE;
DROP TABLE IF EXISTS equipment              CASCADE;
DROP TABLE IF EXISTS inspection_records     CASCADE;
DROP TABLE IF EXISTS toolbox_talks          CASCADE;
DROP TABLE IF EXISTS safety_certifications  CASCADE;
DROP TABLE IF EXISTS safety_incidents       CASCADE;
DROP TABLE IF EXISTS material_requisitions  CASCADE;
DROP TABLE IF EXISTS inventory              CASCADE;
DROP TABLE IF EXISTS materials              CASCADE;
DROP TABLE IF EXISTS subcontracts           CASCADE;
DROP TABLE IF EXISTS invoices               CASCADE;
DROP TABLE IF EXISTS purchase_orders        CASCADE;
DROP TABLE IF EXISTS project_budget         CASCADE;
DROP TABLE IF EXISTS install_rates          CASCADE;
DROP TABLE IF EXISTS timesheets             CASCADE;
DROP TABLE IF EXISTS crew_members           CASCADE;
DROP TABLE IF EXISTS crews                  CASCADE;
DROP TABLE IF EXISTS employee_certifications CASCADE;
DROP TABLE IF EXISTS change_orders          CASCADE;
DROP TABLE IF EXISTS contracts              CASCADE;
DROP TABLE IF EXISTS projects               CASCADE;
DROP TABLE IF EXISTS employees              CASCADE;
DROP TABLE IF EXISTS vendors                CASCADE;
DROP TABLE IF EXISTS clients                CASCADE;
DROP TABLE IF EXISTS material_categories    CASCADE;
DROP TABLE IF EXISTS cost_codes             CASCADE;
DROP TABLE IF EXISTS regions                CASCADE;

-- ============================================================
-- 1. REGIONS
-- ============================================================
CREATE TABLE regions (
    region_id      SERIAL PRIMARY KEY,
    region_code    VARCHAR(20)  NOT NULL UNIQUE,
    region_name    VARCHAR(150) NOT NULL,
    city           VARCHAR(100),
    state          VARCHAR(10),
    country        VARCHAR(50)  DEFAULT 'USA',
    timezone       VARCHAR(100),
    is_active      BOOLEAN      DEFAULT TRUE
);

-- ============================================================
-- 2. COST CODES
-- ============================================================
CREATE TABLE cost_codes (
    cost_code_id     SERIAL PRIMARY KEY,
    code             VARCHAR(20)  NOT NULL UNIQUE,
    description      VARCHAR(200) NOT NULL,
    category         VARCHAR(30),     -- Labor, Material, Equipment, Subcontract, Overhead
    unit_of_measure  VARCHAR(10),
    is_active        BOOLEAN      DEFAULT TRUE
);

-- ============================================================
-- 3. MATERIAL CATEGORIES (self-referencing tree)
-- ============================================================
CREATE TABLE material_categories (
    category_id          SERIAL PRIMARY KEY,
    category_name        VARCHAR(100) NOT NULL,
    description          VARCHAR(255),
    parent_category_id   INTEGER REFERENCES material_categories(category_id)
);
CREATE INDEX idx_matcat_parent ON material_categories(parent_category_id);

-- ============================================================
-- 4. CLIENTS
-- ============================================================
CREATE TABLE clients (
    client_id      SERIAL PRIMARY KEY,
    client_name    VARCHAR(200) NOT NULL,
    industry       VARCHAR(80),
    contact_name   VARCHAR(150),
    contact_email  VARCHAR(200),
    contact_phone  VARCHAR(50),
    address        VARCHAR(500),
    city           VARCHAR(100),
    state          VARCHAR(10),
    region_id      INTEGER REFERENCES regions(region_id),
    is_active      BOOLEAN DEFAULT TRUE
);
CREATE INDEX idx_clients_region ON clients(region_id);

-- ============================================================
-- 5. VENDORS
-- ============================================================
CREATE TABLE vendors (
    vendor_id            SERIAL PRIMARY KEY,
    vendor_name          VARCHAR(200) NOT NULL,
    vendor_type          VARCHAR(50),   -- Material Supplier, Subcontractor, etc.
    trade_specialty      VARCHAR(100),
    contact_name         VARCHAR(150),
    contact_email        VARCHAR(200),
    contact_phone        VARCHAR(50),
    address              VARCHAR(500),
    city                 VARCHAR(100),
    state                VARCHAR(10),
    region_id            INTEGER REFERENCES regions(region_id),
    insurance_expiry     DATE,
    insurance_amount     NUMERIC(14,2),
    is_approved          BOOLEAN DEFAULT TRUE,
    performance_rating   NUMERIC(3,1),
    is_active            BOOLEAN DEFAULT TRUE
);
CREATE INDEX idx_vendors_region ON vendors(region_id);
CREATE INDEX idx_vendors_type   ON vendors(vendor_type);

-- ============================================================
-- 6. EMPLOYEES
-- ============================================================
CREATE TABLE employees (
    employee_id         SERIAL PRIMARY KEY,
    employee_number     VARCHAR(20)  NOT NULL UNIQUE,
    first_name          VARCHAR(80)  NOT NULL,
    last_name           VARCHAR(80)  NOT NULL,
    email               VARCHAR(200),
    phone               VARCHAR(50),
    role                VARCHAR(80),
    department          VARCHAR(80),
    craft_type          VARCHAR(80),
    union_local         VARCHAR(80),
    hire_date           DATE,
    termination_date    DATE,
    hourly_rate         NUMERIC(8,2),
    salary              NUMERIC(12,2),
    employment_type     VARCHAR(20),
    region_id           INTEGER REFERENCES regions(region_id),
    supervisor_id       INTEGER REFERENCES employees(employee_id),
    is_active           BOOLEAN DEFAULT TRUE
);
CREATE INDEX idx_employees_region    ON employees(region_id);
CREATE INDEX idx_employees_role      ON employees(role);
CREATE INDEX idx_employees_dept      ON employees(department);
CREATE INDEX idx_employees_supervisor ON employees(supervisor_id);

-- ============================================================
-- 7. PROJECTS
-- ============================================================
CREATE TABLE projects (
    project_id              SERIAL PRIMARY KEY,
    project_number          VARCHAR(30)  NOT NULL UNIQUE,
    project_name            VARCHAR(255) NOT NULL,
    project_type            VARCHAR(80),
    client_id               INTEGER REFERENCES clients(client_id),
    region_id               INTEGER REFERENCES regions(region_id),
    status                  VARCHAR(30),
    address                 VARCHAR(500),
    city                    VARCHAR(100),
    state                   VARCHAR(10),
    planned_start           DATE,
    planned_end             DATE,
    actual_start            DATE,
    actual_end              DATE,
    estimated_value         NUMERIC(16,2),
    gross_sq_ft             INTEGER,
    floors                  INTEGER,
    project_manager_id      INTEGER REFERENCES employees(employee_id),
    superintendent_id       INTEGER REFERENCES employees(employee_id)
);
CREATE INDEX idx_projects_client  ON projects(client_id);
CREATE INDEX idx_projects_region  ON projects(region_id);
CREATE INDEX idx_projects_status  ON projects(status);
CREATE INDEX idx_projects_pm      ON projects(project_manager_id);

-- ============================================================
-- 8. CONTRACTS
-- ============================================================
CREATE TABLE contracts (
    contract_id              SERIAL PRIMARY KEY,
    project_id               INTEGER NOT NULL REFERENCES projects(project_id),
    contract_number          VARCHAR(30) NOT NULL UNIQUE,
    contract_type            VARCHAR(30),
    contract_value           NUMERIC(16,2),
    signed_date              DATE,
    notice_to_proceed        DATE,
    substantial_completion   DATE,
    final_completion         DATE,
    retainage_pct            NUMERIC(5,2),
    bonded                   BOOLEAN,
    bond_amount              NUMERIC(16,2),
    insurance_expiry         DATE,
    status                   VARCHAR(30)
);
CREATE INDEX idx_contracts_project ON contracts(project_id);

-- ============================================================
-- 9. CHANGE ORDERS
-- ============================================================
CREATE TABLE change_orders (
    change_order_id   SERIAL PRIMARY KEY,
    project_id        INTEGER NOT NULL REFERENCES projects(project_id),
    contract_id       INTEGER REFERENCES contracts(contract_id),
    co_number         VARCHAR(20),
    description       TEXT,
    submitted_date    DATE,
    approved_date     DATE,
    status            VARCHAR(30),
    amount            NUMERIC(14,2),
    days_added        INTEGER,
    co_type           VARCHAR(50),
    approved_by_id    INTEGER REFERENCES employees(employee_id)
);
CREATE INDEX idx_co_project   ON change_orders(project_id);
CREATE INDEX idx_co_status    ON change_orders(status);

-- ============================================================
-- 10. EMPLOYEE CERTIFICATIONS
-- ============================================================
CREATE TABLE employee_certifications (
    cert_id              SERIAL PRIMARY KEY,
    employee_id          INTEGER NOT NULL REFERENCES employees(employee_id),
    certification_name   VARCHAR(150),
    cert_type            VARCHAR(50),
    issuing_body         VARCHAR(100),
    issue_date           DATE,
    expiry_date          DATE,
    cert_number          VARCHAR(50),
    is_active            BOOLEAN DEFAULT TRUE
);
CREATE INDEX idx_ecert_emp  ON employee_certifications(employee_id);

-- ============================================================
-- 11. CREWS
-- ============================================================
CREATE TABLE crews (
    crew_id      SERIAL PRIMARY KEY,
    crew_name    VARCHAR(150),
    project_id   INTEGER NOT NULL REFERENCES projects(project_id),
    foreman_id   INTEGER REFERENCES employees(employee_id),
    craft_type   VARCHAR(80),
    crew_size    INTEGER,
    start_date   DATE,
    end_date     DATE,
    shift        VARCHAR(20),
    is_active    BOOLEAN
);
CREATE INDEX idx_crews_project ON crews(project_id);
CREATE INDEX idx_crews_foreman ON crews(foreman_id);

-- ============================================================
-- 12. CREW MEMBERS
-- ============================================================
CREATE TABLE crew_members (
    crew_member_id  SERIAL PRIMARY KEY,
    crew_id         INTEGER NOT NULL REFERENCES crews(crew_id),
    employee_id     INTEGER NOT NULL REFERENCES employees(employee_id),
    role            VARCHAR(50),
    start_date      DATE,
    end_date        DATE,
    UNIQUE (crew_id, employee_id)
);
CREATE INDEX idx_cm_employee ON crew_members(employee_id);

-- ============================================================
-- 13. TIMESHEETS
-- ============================================================
CREATE TABLE timesheets (
    timesheet_id        SERIAL PRIMARY KEY,
    employee_id         INTEGER NOT NULL REFERENCES employees(employee_id),
    project_id          INTEGER NOT NULL REFERENCES projects(project_id),
    crew_id             INTEGER REFERENCES crews(crew_id),
    work_date           DATE NOT NULL,
    regular_hours       NUMERIC(5,2),
    overtime_hours      NUMERIC(5,2),
    doubletime_hours    NUMERIC(5,2),
    cost_code_id        INTEGER REFERENCES cost_codes(cost_code_id),
    cost_code_desc      VARCHAR(200),
    per_diem            NUMERIC(8,2),
    notes               TEXT,
    approved_by_id      INTEGER REFERENCES employees(employee_id),
    approved_date       DATE
);
CREATE INDEX idx_ts_employee ON timesheets(employee_id);
CREATE INDEX idx_ts_project  ON timesheets(project_id);
CREATE INDEX idx_ts_date     ON timesheets(work_date);

-- ============================================================
-- 14. INSTALL RATES
-- ============================================================
CREATE TABLE install_rates (
    install_rate_id     SERIAL PRIMARY KEY,
    employee_id         INTEGER REFERENCES employees(employee_id),
    project_id          INTEGER NOT NULL REFERENCES projects(project_id),
    crew_id             INTEGER REFERENCES crews(crew_id),
    work_date           DATE,
    activity_code       VARCHAR(50),
    quantity_planned    NUMERIC(10,2),
    quantity_installed  NUMERIC(10,2),
    unit_of_measure     VARCHAR(10),
    install_rate        NUMERIC(10,3),
    hours_worked        NUMERIC(6,2),
    variance_pct        NUMERIC(6,2),
    notes               TEXT
);
CREATE INDEX idx_ir_project  ON install_rates(project_id);
CREATE INDEX idx_ir_employee ON install_rates(employee_id);

-- ============================================================
-- 15. PROJECT BUDGET
-- ============================================================
CREATE TABLE project_budget (
    budget_id              SERIAL PRIMARY KEY,
    project_id             INTEGER NOT NULL REFERENCES projects(project_id),
    cost_code_id           INTEGER NOT NULL REFERENCES cost_codes(cost_code_id),
    description            VARCHAR(255),
    budgeted_hours         NUMERIC(10,1),
    budgeted_cost          NUMERIC(16,2),
    actual_hours           NUMERIC(10,1),
    actual_cost            NUMERIC(16,2),
    committed_cost         NUMERIC(16,2),
    percent_complete       NUMERIC(5,2),
    forecast_at_completion NUMERIC(16,2),
    UNIQUE (project_id, cost_code_id)
);
CREATE INDEX idx_budget_project ON project_budget(project_id);

-- ============================================================
-- 16. PURCHASE ORDERS
-- ============================================================
CREATE TABLE purchase_orders (
    po_id              SERIAL PRIMARY KEY,
    po_number          VARCHAR(20) NOT NULL UNIQUE,
    project_id         INTEGER NOT NULL REFERENCES projects(project_id),
    vendor_id          INTEGER NOT NULL REFERENCES vendors(vendor_id),
    cost_code_id       INTEGER REFERENCES cost_codes(cost_code_id),
    description        VARCHAR(255),
    issue_date         DATE,
    required_date      DATE,
    po_amount          NUMERIC(16,2),
    received_amount    NUMERIC(16,2),
    status             VARCHAR(30),
    delivery_address   VARCHAR(500),
    created_by_id      INTEGER REFERENCES employees(employee_id)
);
CREATE INDEX idx_po_project ON purchase_orders(project_id);
CREATE INDEX idx_po_vendor  ON purchase_orders(vendor_id);
CREATE INDEX idx_po_status  ON purchase_orders(status);

-- ============================================================
-- 17. INVOICES
-- ============================================================
CREATE TABLE invoices (
    invoice_id        SERIAL PRIMARY KEY,
    invoice_number    VARCHAR(30),
    project_id        INTEGER NOT NULL REFERENCES projects(project_id),
    vendor_id         INTEGER REFERENCES vendors(vendor_id),
    po_id             INTEGER REFERENCES purchase_orders(po_id),
    invoice_type      VARCHAR(50),
    invoice_date      DATE,
    due_date          DATE,
    amount            NUMERIC(16,2),
    tax_amount        NUMERIC(12,2),
    retainage_held    NUMERIC(12,2),
    net_amount        NUMERIC(16,2),
    status            VARCHAR(30),
    paid_date         DATE,
    payment_method    VARCHAR(30)
);
CREATE INDEX idx_inv_project ON invoices(project_id);
CREATE INDEX idx_inv_vendor  ON invoices(vendor_id);
CREATE INDEX idx_inv_status  ON invoices(status);

-- ============================================================
-- 18. SUBCONTRACTS
-- ============================================================
CREATE TABLE subcontracts (
    subcontract_id        SERIAL PRIMARY KEY,
    subcontract_number    VARCHAR(20) NOT NULL UNIQUE,
    project_id            INTEGER NOT NULL REFERENCES projects(project_id),
    vendor_id             INTEGER NOT NULL REFERENCES vendors(vendor_id),
    scope_of_work         TEXT,
    trade                 VARCHAR(80),
    contract_value        NUMERIC(16,2),
    executed_date         DATE,
    start_date            DATE,
    end_date              DATE,
    retainage_pct         NUMERIC(5,2),
    amount_billed         NUMERIC(16,2),
    amount_paid           NUMERIC(16,2),
    status                VARCHAR(30),
    performance_rating    NUMERIC(3,1)
);
CREATE INDEX idx_sub_project ON subcontracts(project_id);
CREATE INDEX idx_sub_vendor  ON subcontracts(vendor_id);

-- ============================================================
-- 19. MATERIALS
-- ============================================================
CREATE TABLE materials (
    material_id           SERIAL PRIMARY KEY,
    part_number           VARCHAR(50) NOT NULL UNIQUE,
    description           VARCHAR(255),
    category_id           INTEGER REFERENCES material_categories(category_id),
    manufacturer          VARCHAR(150),
    unit_of_measure       VARCHAR(10),
    unit_cost             NUMERIC(12,4),
    lead_time_days        INTEGER,
    preferred_vendor_id   INTEGER REFERENCES vendors(vendor_id),
    is_active             BOOLEAN DEFAULT TRUE
);
CREATE INDEX idx_materials_cat    ON materials(category_id);
CREATE INDEX idx_materials_vendor ON materials(preferred_vendor_id);

-- ============================================================
-- 20. INVENTORY
-- ============================================================
CREATE TABLE inventory (
    inventory_id         SERIAL PRIMARY KEY,
    material_id          INTEGER NOT NULL REFERENCES materials(material_id),
    region_id            INTEGER NOT NULL REFERENCES regions(region_id),
    warehouse_location   VARCHAR(50),
    quantity_on_hand     NUMERIC(12,1),
    quantity_reserved    NUMERIC(12,1),
    quantity_on_order    NUMERIC(12,1),
    reorder_point        NUMERIC(12,1),
    reorder_quantity     NUMERIC(12,1),
    last_counted_date    DATE,
    UNIQUE (material_id, region_id)
);
CREATE INDEX idx_inventory_region   ON inventory(region_id);
CREATE INDEX idx_inventory_material ON inventory(material_id);

-- ============================================================
-- 21. MATERIAL REQUISITIONS
-- ============================================================
CREATE TABLE material_requisitions (
    requisition_id       SERIAL PRIMARY KEY,
    req_number           VARCHAR(20) NOT NULL UNIQUE,
    project_id           INTEGER NOT NULL REFERENCES projects(project_id),
    material_id          INTEGER NOT NULL REFERENCES materials(material_id),
    requested_by_id      INTEGER REFERENCES employees(employee_id),
    request_date         DATE,
    required_date        DATE,
    quantity_requested   NUMERIC(12,1),
    quantity_issued      NUMERIC(12,1),
    unit_cost            NUMERIC(12,4),
    total_cost           NUMERIC(14,2),
    status               VARCHAR(30),
    po_id                INTEGER REFERENCES purchase_orders(po_id),
    notes                TEXT
);
CREATE INDEX idx_req_project  ON material_requisitions(project_id);
CREATE INDEX idx_req_material ON material_requisitions(material_id);

-- ============================================================
-- 22. SAFETY INCIDENTS
-- ============================================================
CREATE TABLE safety_incidents (
    incident_id              SERIAL PRIMARY KEY,
    incident_number          VARCHAR(20) NOT NULL UNIQUE,
    project_id               INTEGER NOT NULL REFERENCES projects(project_id),
    incident_date            DATE,
    incident_time            VARCHAR(10),
    incident_type            VARCHAR(30),
    severity                 VARCHAR(20),
    description              TEXT,
    location_on_site         VARCHAR(150),
    involved_employee_id     INTEGER REFERENCES employees(employee_id),
    reported_by_id           INTEGER REFERENCES employees(employee_id),
    body_part_affected       VARCHAR(50),
    root_cause               VARCHAR(150),
    corrective_action        VARCHAR(255),
    days_lost                INTEGER,
    osha_recordable          BOOLEAN,
    osha_case_number         VARCHAR(30),
    investigation_complete   BOOLEAN
);
CREATE INDEX idx_inc_project   ON safety_incidents(project_id);
CREATE INDEX idx_inc_type      ON safety_incidents(incident_type);
CREATE INDEX idx_inc_severity  ON safety_incidents(severity);
CREATE INDEX idx_inc_date      ON safety_incidents(incident_date);

-- ============================================================
-- 23. SAFETY CERTIFICATIONS
-- ============================================================
CREATE TABLE safety_certifications (
    safety_cert_id        SERIAL PRIMARY KEY,
    employee_id           INTEGER NOT NULL REFERENCES employees(employee_id),
    certification_name    VARCHAR(150),
    cert_type             VARCHAR(50),
    issuing_body          VARCHAR(100),
    issue_date            DATE,
    expiry_date           DATE,
    cert_number           VARCHAR(50),
    status                VARCHAR(20)
);
CREATE INDEX idx_scert_emp ON safety_certifications(employee_id);

-- ============================================================
-- 24. TOOLBOX TALKS
-- ============================================================
CREATE TABLE toolbox_talks (
    talk_id            SERIAL PRIMARY KEY,
    project_id         INTEGER NOT NULL REFERENCES projects(project_id),
    talk_date          DATE,
    topic              VARCHAR(150),
    conducted_by_id    INTEGER REFERENCES employees(employee_id),
    attendee_count     INTEGER,
    duration_minutes   INTEGER,
    notes              TEXT
);
CREATE INDEX idx_tbt_project ON toolbox_talks(project_id);

-- ============================================================
-- 25. INSPECTION RECORDS
-- ============================================================
CREATE TABLE inspection_records (
    inspection_id        SERIAL PRIMARY KEY,
    project_id           INTEGER NOT NULL REFERENCES projects(project_id),
    inspection_date      DATE,
    inspection_type      VARCHAR(100),
    inspector_id         INTEGER REFERENCES employees(employee_id),
    external_inspector   VARCHAR(80),
    area_inspected       VARCHAR(150),
    result               VARCHAR(20),
    deficiencies_found   INTEGER,
    deficiency_notes     TEXT,
    reinspection_date    DATE
);
CREATE INDEX idx_insp_project ON inspection_records(project_id);

-- ============================================================
-- 26. EQUIPMENT
-- ============================================================
CREATE TABLE equipment (
    equipment_id              SERIAL PRIMARY KEY,
    asset_tag                 VARCHAR(20) NOT NULL UNIQUE,
    equipment_name            VARCHAR(150),
    equipment_type            VARCHAR(100),
    make                      VARCHAR(80),
    model                     VARCHAR(80),
    serial_number             VARCHAR(50),
    year                      INTEGER,
    purchase_date             DATE,
    purchase_cost             NUMERIC(14,2),
    current_value             NUMERIC(14,2),
    status                    VARCHAR(30),
    region_id                 INTEGER REFERENCES regions(region_id),
    last_maintenance_date     DATE,
    next_maintenance_date     DATE,
    calibration_expiry        DATE,
    notes                     TEXT
);
CREATE INDEX idx_eq_region ON equipment(region_id);
CREATE INDEX idx_eq_type   ON equipment(equipment_type);
CREATE INDEX idx_eq_status ON equipment(status);

-- ============================================================
-- 27. EQUIPMENT ASSIGNMENTS
-- ============================================================
CREATE TABLE equipment_assignments (
    assignment_id     SERIAL PRIMARY KEY,
    equipment_id      INTEGER NOT NULL REFERENCES equipment(equipment_id),
    project_id        INTEGER NOT NULL REFERENCES projects(project_id),
    assigned_to_id    INTEGER REFERENCES employees(employee_id),
    assigned_date     DATE,
    return_date       DATE,
    condition_out     VARCHAR(20),
    condition_in      VARCHAR(20),
    daily_rate        NUMERIC(10,2),
    total_cost        NUMERIC(14,2),
    notes             TEXT
);
CREATE INDEX idx_ea_equipment ON equipment_assignments(equipment_id);
CREATE INDEX idx_ea_project   ON equipment_assignments(project_id);

-- ============================================================
-- 28. MAINTENANCE RECORDS
-- ============================================================
CREATE TABLE maintenance_records (
    maintenance_id          SERIAL PRIMARY KEY,
    equipment_id            INTEGER NOT NULL REFERENCES equipment(equipment_id),
    maintenance_date        DATE,
    maintenance_type        VARCHAR(30),
    performed_by            VARCHAR(50),
    vendor_id               INTEGER REFERENCES vendors(vendor_id),
    description             TEXT,
    parts_replaced          VARCHAR(255),
    cost                    NUMERIC(12,2),
    hours_out_of_service    NUMERIC(6,1),
    next_maintenance_date   DATE
);
CREATE INDEX idx_mr_equipment ON maintenance_records(equipment_id);

-- ============================================================
-- 29. BIM MODELS
-- ============================================================
CREATE TABLE bim_models (
    bim_id              SERIAL PRIMARY KEY,
    project_id          INTEGER NOT NULL REFERENCES projects(project_id),
    model_name          VARCHAR(150),
    discipline          VARCHAR(50),
    model_version       VARCHAR(20),
    software            VARCHAR(80),
    file_name           VARCHAR(255),
    file_size_mb        NUMERIC(10,1),
    clash_count         INTEGER,
    resolved_clashes    INTEGER,
    created_by_id       INTEGER REFERENCES employees(employee_id),
    last_updated        DATE,
    status              VARCHAR(30)
);
CREATE INDEX idx_bim_project ON bim_models(project_id);

-- ============================================================
-- 30. PREFAB ASSEMBLIES
-- ============================================================
CREATE TABLE prefab_assemblies (
    assembly_id            SERIAL PRIMARY KEY,
    project_id             INTEGER NOT NULL REFERENCES projects(project_id),
    bim_id                 INTEGER REFERENCES bim_models(bim_id),
    assembly_number        VARCHAR(30),
    assembly_name          VARCHAR(150),
    assembly_type          VARCHAR(80),
    quantity               INTEGER,
    estimated_hours        NUMERIC(10,1),
    actual_hours           NUMERIC(10,1),
    material_cost          NUMERIC(14,2),
    labor_cost             NUMERIC(14,2),
    status                 VARCHAR(30),
    fabrication_start      DATE,
    fabrication_end        DATE,
    ship_date              DATE,
    install_date           DATE,
    location_in_building   VARCHAR(150)
);
CREATE INDEX idx_pa_project ON prefab_assemblies(project_id);

-- ============================================================
-- 31. WORK ACTIVITIES
-- ============================================================
CREATE TABLE work_activities (
    activity_id          SERIAL PRIMARY KEY,
    project_id           INTEGER NOT NULL REFERENCES projects(project_id),
    activity_code        VARCHAR(50),
    activity_name        VARCHAR(150),
    phase                VARCHAR(50),
    planned_start        DATE,
    planned_finish       DATE,
    actual_start         DATE,
    actual_finish        DATE,
    budgeted_hours       NUMERIC(10,1),
    actual_hours         NUMERIC(10,1),
    percent_complete     NUMERIC(5,2),
    predecessor_id       INTEGER REFERENCES work_activities(activity_id),
    cost_code_id         INTEGER REFERENCES cost_codes(cost_code_id),
    status               VARCHAR(30)
);
CREATE INDEX idx_wa_project ON work_activities(project_id);
CREATE INDEX idx_wa_phase   ON work_activities(phase);
CREATE INDEX idx_wa_status  ON work_activities(status);

-- ============================================================
-- 32. PRODUCTIVITY LOGS
-- ============================================================
CREATE TABLE productivity_logs (
    log_id               SERIAL PRIMARY KEY,
    project_id           INTEGER NOT NULL REFERENCES projects(project_id),
    crew_id              INTEGER REFERENCES crews(crew_id),
    activity_id          INTEGER REFERENCES work_activities(activity_id),
    log_date             DATE,
    crew_size            INTEGER,
    hours_worked         NUMERIC(8,2),
    quantity_planned     NUMERIC(12,1),
    quantity_installed   NUMERIC(12,1),
    unit_of_measure      VARCHAR(10),
    install_rate         NUMERIC(10,3),
    weather_condition    VARCHAR(30),
    delay_hours          NUMERIC(6,2),
    delay_reason         VARCHAR(80),
    notes                TEXT
);
CREATE INDEX idx_pl_project  ON productivity_logs(project_id);
CREATE INDEX idx_pl_date     ON productivity_logs(log_date);
CREATE INDEX idx_pl_activity ON productivity_logs(activity_id);

-- ============================================================
-- 33. RFIs
-- ============================================================
CREATE TABLE rfis (
    rfi_id                  SERIAL PRIMARY KEY,
    project_id              INTEGER NOT NULL REFERENCES projects(project_id),
    rfi_number              VARCHAR(20),
    subject                 VARCHAR(255),
    description             TEXT,
    submitted_by_id         INTEGER REFERENCES employees(employee_id),
    submitted_date          DATE,
    required_by_date        DATE,
    answered_date           DATE,
    status                  VARCHAR(30),
    cost_impact             NUMERIC(14,2),
    schedule_impact_days    INTEGER,
    answer                  TEXT
);
CREATE INDEX idx_rfi_project ON rfis(project_id);
CREATE INDEX idx_rfi_status  ON rfis(status);

-- ============================================================
-- 34. SUBMITTALS
-- ============================================================
CREATE TABLE submittals (
    submittal_id         SERIAL PRIMARY KEY,
    project_id           INTEGER NOT NULL REFERENCES projects(project_id),
    submittal_number     VARCHAR(20),
    spec_section         VARCHAR(80),
    description          TEXT,
    vendor_id            INTEGER REFERENCES vendors(vendor_id),
    submitted_date       DATE,
    required_by_date     DATE,
    reviewed_date        DATE,
    status               VARCHAR(30),
    reviewer_id          INTEGER REFERENCES employees(employee_id),
    notes                TEXT
);
CREATE INDEX idx_sub2_project ON submittals(project_id);
CREATE INDEX idx_sub2_status  ON submittals(status);

-- ============================================================
-- 35. PUNCHLIST ITEMS
-- ============================================================
CREATE TABLE punchlist_items (
    item_id            SERIAL PRIMARY KEY,
    project_id         INTEGER NOT NULL REFERENCES projects(project_id),
    item_number        VARCHAR(20),
    area               VARCHAR(150),
    description        TEXT,
    priority           VARCHAR(20),
    assigned_to_id     INTEGER REFERENCES employees(employee_id),
    identified_date    DATE,
    due_date           DATE,
    completed_date     DATE,
    status             VARCHAR(30),
    verified_by_id     INTEGER REFERENCES employees(employee_id),
    cost_to_complete   NUMERIC(12,2)
);
CREATE INDEX idx_pli_project ON punchlist_items(project_id);
CREATE INDEX idx_pli_status  ON punchlist_items(status);

-- ============================================================
-- 36. PROJECT DOCUMENTS
-- ============================================================
CREATE TABLE project_documents (
    document_id       SERIAL PRIMARY KEY,
    project_id        INTEGER NOT NULL REFERENCES projects(project_id),
    document_type     VARCHAR(80),
    document_name     VARCHAR(255),
    document_number   VARCHAR(50),
    revision          VARCHAR(20),
    prepared_by_id    INTEGER REFERENCES employees(employee_id),
    prepared_date     DATE,
    approved_by_id    INTEGER REFERENCES employees(employee_id),
    approved_date     DATE,
    status            VARCHAR(30),
    file_path         VARCHAR(500),
    notes             TEXT
);
CREATE INDEX idx_doc_project ON project_documents(project_id);
CREATE INDEX idx_doc_type    ON project_documents(document_type);

-- ============================================================
-- 37. WARRANTIES
-- ============================================================
CREATE TABLE warranties (
    warranty_id          SERIAL PRIMARY KEY,
    project_id           INTEGER NOT NULL REFERENCES projects(project_id),
    vendor_id            INTEGER REFERENCES vendors(vendor_id),
    warranty_type        VARCHAR(80),
    description          TEXT,
    equipment_covered    VARCHAR(255),
    start_date           DATE,
    end_date             DATE,
    warranty_value       NUMERIC(14,2),
    contact_name         VARCHAR(150),
    contact_phone        VARCHAR(50),
    contact_email        VARCHAR(200),
    status               VARCHAR(20)
);
CREATE INDEX idx_war_project ON warranties(project_id);
CREATE INDEX idx_war_status  ON warranties(status);

COMMIT;

-- ============================================================
-- Schema ready. Run rosendin_seed.sql next, then ANALYZE.
-- ============================================================
