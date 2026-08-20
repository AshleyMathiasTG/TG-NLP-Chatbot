# Rosendin Electric — Live Database Schema Reference

Auto-generated from PostgreSQL `information_schema`. Do not edit by hand.
Tables: **37**.

## Tables

### `bim_models`  (120 rows)
- Primary key: `bim_id`

| Column | Type | Nullable |
|---|---|---|
| `bim_id` | integer | NO |
| `project_id` | integer | NO |
| `model_name` | varchar(150) | YES |
| `discipline` | varchar(50) | YES |
| `model_version` | varchar(20) | YES |
| `software` | varchar(80) | YES |
| `file_name` | varchar(255) | YES |
| `file_size_mb` | numeric(10,1) | YES |
| `clash_count` | integer | YES |
| `resolved_clashes` | integer | YES |
| `created_by_id` | integer | YES |
| `last_updated` | date | YES |
| `status` | varchar(30) | YES |

**Foreign keys:**
- `created_by_id` -> `employees.employee_id`
- `project_id` -> `projects.project_id`

**Known column values:**
- `discipline` in ('Electrical', 'Fire Alarm', 'Low Voltage')
- `status` in ('Approved', 'Draft', 'In Review', 'Superseded')

### `change_orders`  (320 rows)
- Primary key: `change_order_id`

| Column | Type | Nullable |
|---|---|---|
| `change_order_id` | integer | NO |
| `project_id` | integer | NO |
| `contract_id` | integer | YES |
| `co_number` | varchar(20) | YES |
| `description` | text | YES |
| `submitted_date` | date | YES |
| `approved_date` | date | YES |
| `status` | varchar(30) | YES |
| `amount` | numeric(14,2) | YES |
| `days_added` | integer | YES |
| `co_type` | varchar(50) | YES |
| `approved_by_id` | integer | YES |

**Foreign keys:**
- `approved_by_id` -> `employees.employee_id`
- `contract_id` -> `contracts.contract_id`
- `project_id` -> `projects.project_id`

**Known column values:**
- `status` in ('Approved', 'Pending', 'Rejected', 'Void')
- `co_type` in ('Design Error', 'Differing Conditions', 'Force Majeure', 'Material Escalation', 'Owner Requested', 'Scope Expansion', 'Value Engineering')

### `clients`  (60 rows)
- Primary key: `client_id`

| Column | Type | Nullable |
|---|---|---|
| `client_id` | integer | NO |
| `client_name` | varchar(200) | NO |
| `industry` | varchar(80) | YES |
| `contact_name` | varchar(150) | YES |
| `contact_email` | varchar(200) | YES |
| `contact_phone` | varchar(50) | YES |
| `address` | varchar(500) | YES |
| `city` | varchar(100) | YES |
| `state` | varchar(10) | YES |
| `region_id` | integer | YES |
| `is_active` | boolean | YES |

**Foreign keys:**
- `region_id` -> `regions.region_id`

**Known column values:**
- `industry` in ('Commercial Office', 'Data Center', 'Education', 'Government', 'Healthcare', 'Hospitality', 'Manufacturing', 'Multi-Family Residential', 'Renewable Energy', 'Retail', 'Semiconductor', 'Transportation')

### `contracts`  (60 rows)
- Primary key: `contract_id`

| Column | Type | Nullable |
|---|---|---|
| `contract_id` | integer | NO |
| `project_id` | integer | NO |
| `contract_number` | varchar(30) | NO |
| `contract_type` | varchar(30) | YES |
| `contract_value` | numeric(16,2) | YES |
| `signed_date` | date | YES |
| `notice_to_proceed` | date | YES |
| `substantial_completion` | date | YES |
| `final_completion` | date | YES |
| `retainage_pct` | numeric(5,2) | YES |
| `bonded` | boolean | YES |
| `bond_amount` | numeric(16,2) | YES |
| `insurance_expiry` | date | YES |
| `status` | varchar(30) | YES |

**Foreign keys:**
- `project_id` -> `projects.project_id`

**Known column values:**
- `contract_type` in ('Design-Build', 'GMP', 'Lump Sum', 'T&M', 'Unit Price')
- `status` in ('Active', 'Closed', 'Draft', 'Executed')

### `cost_codes`  (65 rows)
- Primary key: `cost_code_id`

| Column | Type | Nullable |
|---|---|---|
| `cost_code_id` | integer | NO |
| `code` | varchar(20) | NO |
| `description` | varchar(200) | NO |
| `category` | varchar(30) | YES |
| `unit_of_measure` | varchar(10) | YES |
| `is_active` | boolean | YES |

**Known column values:**
- `category` in ('Equipment', 'Labor', 'Material', 'Overhead', 'Subcontract')

### `crew_members`  (420 rows)
- Primary key: `crew_member_id`

| Column | Type | Nullable |
|---|---|---|
| `crew_member_id` | integer | NO |
| `crew_id` | integer | NO |
| `employee_id` | integer | NO |
| `role` | varchar(50) | YES |
| `start_date` | date | YES |
| `end_date` | date | YES |

**Foreign keys:**
- `crew_id` -> `crews.crew_id`
- `employee_id` -> `employees.employee_id`

### `crews`  (80 rows)
- Primary key: `crew_id`

| Column | Type | Nullable |
|---|---|---|
| `crew_id` | integer | NO |
| `crew_name` | varchar(150) | YES |
| `project_id` | integer | NO |
| `foreman_id` | integer | YES |
| `craft_type` | varchar(80) | YES |
| `crew_size` | integer | YES |
| `start_date` | date | YES |
| `end_date` | date | YES |
| `shift` | varchar(20) | YES |
| `is_active` | boolean | YES |

**Foreign keys:**
- `foreman_id` -> `employees.employee_id`
- `project_id` -> `projects.project_id`

**Known column values:**
- `shift` in ('Day', 'Evening', 'Night')

### `employee_certifications`  (420 rows)
- Primary key: `cert_id`

| Column | Type | Nullable |
|---|---|---|
| `cert_id` | integer | NO |
| `employee_id` | integer | NO |
| `certification_name` | varchar(150) | YES |
| `cert_type` | varchar(50) | YES |
| `issuing_body` | varchar(100) | YES |
| `issue_date` | date | YES |
| `expiry_date` | date | YES |
| `cert_number` | varchar(50) | YES |
| `is_active` | boolean | YES |

**Foreign keys:**
- `employee_id` -> `employees.employee_id`

**Known column values:**
- `cert_type` in ('Equipment', 'License', 'OSHA', 'Safety')

### `employees`  (350 rows)
- Primary key: `employee_id`

| Column | Type | Nullable |
|---|---|---|
| `employee_id` | integer | NO |
| `employee_number` | varchar(20) | NO |
| `first_name` | varchar(80) | NO |
| `last_name` | varchar(80) | NO |
| `email` | varchar(200) | YES |
| `phone` | varchar(50) | YES |
| `role` | varchar(80) | YES |
| `department` | varchar(80) | YES |
| `craft_type` | varchar(80) | YES |
| `union_local` | varchar(80) | YES |
| `hire_date` | date | YES |
| `termination_date` | date | YES |
| `hourly_rate` | numeric(8,2) | YES |
| `salary` | numeric(12,2) | YES |
| `employment_type` | varchar(20) | YES |
| `region_id` | integer | YES |
| `supervisor_id` | integer | YES |
| `is_active` | boolean | YES |

**Foreign keys:**
- `region_id` -> `regions.region_id`
- `supervisor_id` -> `employees.employee_id`

**Known column values:**
- `employment_type` in ('Hourly', 'Salaried')

### `equipment`  (300 rows)
- Primary key: `equipment_id`

| Column | Type | Nullable |
|---|---|---|
| `equipment_id` | integer | NO |
| `asset_tag` | varchar(20) | NO |
| `equipment_name` | varchar(150) | YES |
| `equipment_type` | varchar(100) | YES |
| `make` | varchar(80) | YES |
| `model` | varchar(80) | YES |
| `serial_number` | varchar(50) | YES |
| `year` | integer | YES |
| `purchase_date` | date | YES |
| `purchase_cost` | numeric(14,2) | YES |
| `current_value` | numeric(14,2) | YES |
| `status` | varchar(30) | YES |
| `region_id` | integer | YES |
| `last_maintenance_date` | date | YES |
| `next_maintenance_date` | date | YES |
| `calibration_expiry` | date | YES |
| `notes` | text | YES |

**Foreign keys:**
- `region_id` -> `regions.region_id`

**Known column values:**
- `status` in ('Available', 'In Repair', 'In Use', 'Retired')

### `equipment_assignments`  (350 rows)
- Primary key: `assignment_id`

| Column | Type | Nullable |
|---|---|---|
| `assignment_id` | integer | NO |
| `equipment_id` | integer | NO |
| `project_id` | integer | NO |
| `assigned_to_id` | integer | YES |
| `assigned_date` | date | YES |
| `return_date` | date | YES |
| `condition_out` | varchar(20) | YES |
| `condition_in` | varchar(20) | YES |
| `daily_rate` | numeric(10,2) | YES |
| `total_cost` | numeric(14,2) | YES |
| `notes` | text | YES |

**Foreign keys:**
- `assigned_to_id` -> `employees.employee_id`
- `equipment_id` -> `equipment.equipment_id`
- `project_id` -> `projects.project_id`

### `inspection_records`  (310 rows)
- Primary key: `inspection_id`

| Column | Type | Nullable |
|---|---|---|
| `inspection_id` | integer | NO |
| `project_id` | integer | NO |
| `inspection_date` | date | YES |
| `inspection_type` | varchar(100) | YES |
| `inspector_id` | integer | YES |
| `external_inspector` | varchar(80) | YES |
| `area_inspected` | varchar(150) | YES |
| `result` | varchar(20) | YES |
| `deficiencies_found` | integer | YES |
| `deficiency_notes` | text | YES |
| `reinspection_date` | date | YES |

**Foreign keys:**
- `inspector_id` -> `employees.employee_id`
- `project_id` -> `projects.project_id`

**Known column values:**
- `result` in ('Conditional', 'Fail', 'Pass', 'Pending')

### `install_rates`  (360 rows)
- Primary key: `install_rate_id`

| Column | Type | Nullable |
|---|---|---|
| `install_rate_id` | integer | NO |
| `employee_id` | integer | YES |
| `project_id` | integer | NO |
| `crew_id` | integer | YES |
| `work_date` | date | YES |
| `activity_code` | varchar(50) | YES |
| `quantity_planned` | numeric(10,2) | YES |
| `quantity_installed` | numeric(10,2) | YES |
| `unit_of_measure` | varchar(10) | YES |
| `install_rate` | numeric(10,3) | YES |
| `hours_worked` | numeric(6,2) | YES |
| `variance_pct` | numeric(6,2) | YES |
| `notes` | text | YES |

**Foreign keys:**
- `crew_id` -> `crews.crew_id`
- `employee_id` -> `employees.employee_id`
- `project_id` -> `projects.project_id`

### `inventory`  (850 rows)
- Primary key: `inventory_id`

| Column | Type | Nullable |
|---|---|---|
| `inventory_id` | integer | NO |
| `material_id` | integer | NO |
| `region_id` | integer | NO |
| `warehouse_location` | varchar(50) | YES |
| `quantity_on_hand` | numeric(12,1) | YES |
| `quantity_reserved` | numeric(12,1) | YES |
| `quantity_on_order` | numeric(12,1) | YES |
| `reorder_point` | numeric(12,1) | YES |
| `reorder_quantity` | numeric(12,1) | YES |
| `last_counted_date` | date | YES |

**Foreign keys:**
- `material_id` -> `materials.material_id`
- `region_id` -> `regions.region_id`

### `invoices`  (420 rows)
- Primary key: `invoice_id`

| Column | Type | Nullable |
|---|---|---|
| `invoice_id` | integer | NO |
| `invoice_number` | varchar(30) | YES |
| `project_id` | integer | NO |
| `vendor_id` | integer | YES |
| `po_id` | integer | YES |
| `invoice_type` | varchar(50) | YES |
| `invoice_date` | date | YES |
| `due_date` | date | YES |
| `amount` | numeric(16,2) | YES |
| `tax_amount` | numeric(12,2) | YES |
| `retainage_held` | numeric(12,2) | YES |
| `net_amount` | numeric(16,2) | YES |
| `status` | varchar(30) | YES |
| `paid_date` | date | YES |
| `payment_method` | varchar(30) | YES |

**Foreign keys:**
- `po_id` -> `purchase_orders.po_id`
- `project_id` -> `projects.project_id`
- `vendor_id` -> `vendors.vendor_id`

**Known column values:**
- `invoice_type` in ('Client Billing', 'Subcontractor', 'Vendor')
- `status` in ('Approved', 'Disputed', 'Paid', 'Pending')
- `payment_method` in ('ACH', 'Check', 'Credit Card', 'Wire Transfer')

### `maintenance_records`  (300 rows)
- Primary key: `maintenance_id`

| Column | Type | Nullable |
|---|---|---|
| `maintenance_id` | integer | NO |
| `equipment_id` | integer | NO |
| `maintenance_date` | date | YES |
| `maintenance_type` | varchar(30) | YES |
| `performed_by` | varchar(50) | YES |
| `vendor_id` | integer | YES |
| `description` | text | YES |
| `parts_replaced` | varchar(255) | YES |
| `cost` | numeric(12,2) | YES |
| `hours_out_of_service` | numeric(6,1) | YES |
| `next_maintenance_date` | date | YES |

**Foreign keys:**
- `equipment_id` -> `equipment.equipment_id`
- `vendor_id` -> `vendors.vendor_id`

**Known column values:**
- `maintenance_type` in ('Calibration', 'Corrective', 'Inspection', 'Preventive')

### `material_categories`  (35 rows)
- Primary key: `category_id`

| Column | Type | Nullable |
|---|---|---|
| `category_id` | integer | NO |
| `category_name` | varchar(100) | NO |
| `description` | varchar(255) | YES |
| `parent_category_id` | integer | YES |

**Foreign keys:**
- `parent_category_id` -> `material_categories.category_id`

### `material_requisitions`  (380 rows)
- Primary key: `requisition_id`

| Column | Type | Nullable |
|---|---|---|
| `requisition_id` | integer | NO |
| `req_number` | varchar(20) | NO |
| `project_id` | integer | NO |
| `material_id` | integer | NO |
| `requested_by_id` | integer | YES |
| `request_date` | date | YES |
| `required_date` | date | YES |
| `quantity_requested` | numeric(12,1) | YES |
| `quantity_issued` | numeric(12,1) | YES |
| `unit_cost` | numeric(12,4) | YES |
| `total_cost` | numeric(14,2) | YES |
| `status` | varchar(30) | YES |
| `po_id` | integer | YES |
| `notes` | text | YES |

**Foreign keys:**
- `material_id` -> `materials.material_id`
- `po_id` -> `purchase_orders.po_id`
- `project_id` -> `projects.project_id`
- `requested_by_id` -> `employees.employee_id`

**Known column values:**
- `status` in ('Approved', 'Cancelled', 'Issued', 'Partial', 'Pending')

### `materials`  (132 rows)
- Primary key: `material_id`

| Column | Type | Nullable |
|---|---|---|
| `material_id` | integer | NO |
| `part_number` | varchar(50) | NO |
| `description` | varchar(255) | YES |
| `category_id` | integer | YES |
| `manufacturer` | varchar(150) | YES |
| `unit_of_measure` | varchar(10) | YES |
| `unit_cost` | numeric(12,4) | YES |
| `lead_time_days` | integer | YES |
| `preferred_vendor_id` | integer | YES |
| `is_active` | boolean | YES |

**Foreign keys:**
- `category_id` -> `material_categories.category_id`
- `preferred_vendor_id` -> `vendors.vendor_id`

### `prefab_assemblies`  (320 rows)
- Primary key: `assembly_id`

| Column | Type | Nullable |
|---|---|---|
| `assembly_id` | integer | NO |
| `project_id` | integer | NO |
| `bim_id` | integer | YES |
| `assembly_number` | varchar(30) | YES |
| `assembly_name` | varchar(150) | YES |
| `assembly_type` | varchar(80) | YES |
| `quantity` | integer | YES |
| `estimated_hours` | numeric(10,1) | YES |
| `actual_hours` | numeric(10,1) | YES |
| `material_cost` | numeric(14,2) | YES |
| `labor_cost` | numeric(14,2) | YES |
| `status` | varchar(30) | YES |
| `fabrication_start` | date | YES |
| `fabrication_end` | date | YES |
| `ship_date` | date | YES |
| `install_date` | date | YES |
| `location_in_building` | varchar(150) | YES |

**Foreign keys:**
- `bim_id` -> `bim_models.bim_id`
- `project_id` -> `projects.project_id`

**Known column values:**
- `assembly_type` in ('Conduit Kit', 'Device Package', 'Distribution Kit', 'Header Assembly', 'Junction Box Assembly', 'Lighting Control Panel', 'Motor Starter Package', 'Panel Assembly', 'Raceway Kit', 'Wire Harness')
- `status` in ('Complete', 'Designed', 'In Fabrication', 'Installed', 'Shipped')

### `productivity_logs`  (400 rows)
- Primary key: `log_id`

| Column | Type | Nullable |
|---|---|---|
| `log_id` | integer | NO |
| `project_id` | integer | NO |
| `crew_id` | integer | YES |
| `activity_id` | integer | YES |
| `log_date` | date | YES |
| `crew_size` | integer | YES |
| `hours_worked` | numeric(8,2) | YES |
| `quantity_planned` | numeric(12,1) | YES |
| `quantity_installed` | numeric(12,1) | YES |
| `unit_of_measure` | varchar(10) | YES |
| `install_rate` | numeric(10,3) | YES |
| `weather_condition` | varchar(30) | YES |
| `delay_hours` | numeric(6,2) | YES |
| `delay_reason` | varchar(80) | YES |
| `notes` | text | YES |

**Foreign keys:**
- `activity_id` -> `work_activities.activity_id`
- `crew_id` -> `crews.crew_id`
- `project_id` -> `projects.project_id`

**Known column values:**
- `weather_condition` in ('Clear', 'Cloudy', 'Cold (<35°F)', 'Hot (>95°F)', 'Light Rain', 'Windy')
- `delay_reason` in ('Access not available', 'Change in scope', 'Drawing not released', 'Equipment breakdown', 'Inspection hold', 'Manpower shortage', 'Material delay', 'Other trade conflict', 'Owner delay', 'RFI pending', 'Weather')

### `project_budget`  (354 rows)
- Primary key: `budget_id`

| Column | Type | Nullable |
|---|---|---|
| `budget_id` | integer | NO |
| `project_id` | integer | NO |
| `cost_code_id` | integer | NO |
| `description` | varchar(255) | YES |
| `budgeted_hours` | numeric(10,1) | YES |
| `budgeted_cost` | numeric(16,2) | YES |
| `actual_hours` | numeric(10,1) | YES |
| `actual_cost` | numeric(16,2) | YES |
| `committed_cost` | numeric(16,2) | YES |
| `percent_complete` | numeric(5,2) | YES |
| `forecast_at_completion` | numeric(16,2) | YES |

**Foreign keys:**
- `cost_code_id` -> `cost_codes.cost_code_id`
- `project_id` -> `projects.project_id`

### `project_documents`  (320 rows)
- Primary key: `document_id`

| Column | Type | Nullable |
|---|---|---|
| `document_id` | integer | NO |
| `project_id` | integer | NO |
| `document_type` | varchar(80) | YES |
| `document_name` | varchar(255) | YES |
| `document_number` | varchar(50) | YES |
| `revision` | varchar(20) | YES |
| `prepared_by_id` | integer | YES |
| `prepared_date` | date | YES |
| `approved_by_id` | integer | YES |
| `approved_date` | date | YES |
| `status` | varchar(30) | YES |
| `file_path` | varchar(500) | YES |
| `notes` | text | YES |

**Foreign keys:**
- `approved_by_id` -> `employees.employee_id`
- `prepared_by_id` -> `employees.employee_id`
- `project_id` -> `projects.project_id`

**Known column values:**
- `document_type` in ('Arc Flash Study', 'As-Built Drawing', 'Certificate of Final Completion', 'Certificate of Substantial Completion', 'Equipment Submittal', 'Inspection Report', 'Load Schedule', 'O&M Manual', 'Permit Card', 'Short Circuit Study', 'Spare Parts List', 'Test & Commissioning Report', 'Training Record', 'Warranty Certificate')
- `status` in ('Draft', 'Final', 'Superseded')

### `projects`  (60 rows)
- Primary key: `project_id`

| Column | Type | Nullable |
|---|---|---|
| `project_id` | integer | NO |
| `project_number` | varchar(30) | NO |
| `project_name` | varchar(255) | NO |
| `project_type` | varchar(80) | YES |
| `client_id` | integer | YES |
| `region_id` | integer | YES |
| `status` | varchar(30) | YES |
| `address` | varchar(500) | YES |
| `city` | varchar(100) | YES |
| `state` | varchar(10) | YES |
| `planned_start` | date | YES |
| `planned_end` | date | YES |
| `actual_start` | date | YES |
| `actual_end` | date | YES |
| `estimated_value` | numeric(16,2) | YES |
| `gross_sq_ft` | integer | YES |
| `floors` | integer | YES |
| `project_manager_id` | integer | YES |
| `superintendent_id` | integer | YES |

**Foreign keys:**
- `client_id` -> `clients.client_id`
- `project_manager_id` -> `employees.employee_id`
- `region_id` -> `regions.region_id`
- `superintendent_id` -> `employees.employee_id`

**Known column values:**
- `status` in ('Active', 'Closeout', 'Complete', 'On Hold', 'Preconstruction')

### `punchlist_items`  (430 rows)
- Primary key: `item_id`

| Column | Type | Nullable |
|---|---|---|
| `item_id` | integer | NO |
| `project_id` | integer | NO |
| `item_number` | varchar(20) | YES |
| `area` | varchar(150) | YES |
| `description` | text | YES |
| `priority` | varchar(20) | YES |
| `assigned_to_id` | integer | YES |
| `identified_date` | date | YES |
| `due_date` | date | YES |
| `completed_date` | date | YES |
| `status` | varchar(30) | YES |
| `verified_by_id` | integer | YES |
| `cost_to_complete` | numeric(12,2) | YES |

**Foreign keys:**
- `assigned_to_id` -> `employees.employee_id`
- `project_id` -> `projects.project_id`
- `verified_by_id` -> `employees.employee_id`

**Known column values:**
- `priority` in ('Critical', 'High', 'Low', 'Medium')
- `status` in ('Complete', 'In Progress', 'Open', 'Verified')

### `purchase_orders`  (400 rows)
- Primary key: `po_id`

| Column | Type | Nullable |
|---|---|---|
| `po_id` | integer | NO |
| `po_number` | varchar(20) | NO |
| `project_id` | integer | NO |
| `vendor_id` | integer | NO |
| `cost_code_id` | integer | YES |
| `description` | varchar(255) | YES |
| `issue_date` | date | YES |
| `required_date` | date | YES |
| `po_amount` | numeric(16,2) | YES |
| `received_amount` | numeric(16,2) | YES |
| `status` | varchar(30) | YES |
| `delivery_address` | varchar(500) | YES |
| `created_by_id` | integer | YES |

**Foreign keys:**
- `cost_code_id` -> `cost_codes.cost_code_id`
- `created_by_id` -> `employees.employee_id`
- `project_id` -> `projects.project_id`
- `vendor_id` -> `vendors.vendor_id`

**Known column values:**
- `status` in ('Cancelled', 'Complete', 'Draft', 'Issued', 'Partial')

### `regions`  (20 rows)
- Primary key: `region_id`

| Column | Type | Nullable |
|---|---|---|
| `region_id` | integer | NO |
| `region_code` | varchar(20) | NO |
| `region_name` | varchar(150) | NO |
| `city` | varchar(100) | YES |
| `state` | varchar(10) | YES |
| `country` | varchar(50) | YES |
| `timezone` | varchar(100) | YES |
| `is_active` | boolean | YES |

### `rfis`  (350 rows)
- Primary key: `rfi_id`

| Column | Type | Nullable |
|---|---|---|
| `rfi_id` | integer | NO |
| `project_id` | integer | NO |
| `rfi_number` | varchar(20) | YES |
| `subject` | varchar(255) | YES |
| `description` | text | YES |
| `submitted_by_id` | integer | YES |
| `submitted_date` | date | YES |
| `required_by_date` | date | YES |
| `answered_date` | date | YES |
| `status` | varchar(30) | YES |
| `cost_impact` | numeric(14,2) | YES |
| `schedule_impact_days` | integer | YES |
| `answer` | text | YES |

**Foreign keys:**
- `project_id` -> `projects.project_id`
- `submitted_by_id` -> `employees.employee_id`

**Known column values:**
- `status` in ('Answered', 'Closed', 'Open', 'Void')

### `safety_certifications`  (420 rows)
- Primary key: `safety_cert_id`

| Column | Type | Nullable |
|---|---|---|
| `safety_cert_id` | integer | NO |
| `employee_id` | integer | NO |
| `certification_name` | varchar(150) | YES |
| `cert_type` | varchar(50) | YES |
| `issuing_body` | varchar(100) | YES |
| `issue_date` | date | YES |
| `expiry_date` | date | YES |
| `cert_number` | varchar(50) | YES |
| `status` | varchar(20) | YES |

**Foreign keys:**
- `employee_id` -> `employees.employee_id`

**Known column values:**
- `cert_type` in ('Equipment', 'License', 'OSHA', 'Safety')
- `status` in ('Active', 'Expired')

### `safety_incidents`  (310 rows)
- Primary key: `incident_id`

| Column | Type | Nullable |
|---|---|---|
| `incident_id` | integer | NO |
| `incident_number` | varchar(20) | NO |
| `project_id` | integer | NO |
| `incident_date` | date | YES |
| `incident_time` | varchar(10) | YES |
| `incident_type` | varchar(30) | YES |
| `severity` | varchar(20) | YES |
| `description` | text | YES |
| `location_on_site` | varchar(150) | YES |
| `involved_employee_id` | integer | YES |
| `reported_by_id` | integer | YES |
| `body_part_affected` | varchar(50) | YES |
| `root_cause` | varchar(150) | YES |
| `corrective_action` | varchar(255) | YES |
| `days_lost` | integer | YES |
| `osha_recordable` | boolean | YES |
| `osha_case_number` | varchar(30) | YES |
| `investigation_complete` | boolean | YES |

**Foreign keys:**
- `involved_employee_id` -> `employees.employee_id`
- `project_id` -> `projects.project_id`
- `reported_by_id` -> `employees.employee_id`

**Known column values:**
- `incident_type` in ('First Aid', 'LTA', 'Near Miss', 'Property Damage', 'Recordable')
- `severity` in ('High', 'Low', 'Medium')

### `subcontracts`  (220 rows)
- Primary key: `subcontract_id`

| Column | Type | Nullable |
|---|---|---|
| `subcontract_id` | integer | NO |
| `subcontract_number` | varchar(20) | NO |
| `project_id` | integer | NO |
| `vendor_id` | integer | NO |
| `scope_of_work` | text | YES |
| `trade` | varchar(80) | YES |
| `contract_value` | numeric(16,2) | YES |
| `executed_date` | date | YES |
| `start_date` | date | YES |
| `end_date` | date | YES |
| `retainage_pct` | numeric(5,2) | YES |
| `amount_billed` | numeric(16,2) | YES |
| `amount_paid` | numeric(16,2) | YES |
| `status` | varchar(30) | YES |
| `performance_rating` | numeric(3,1) | YES |

**Foreign keys:**
- `project_id` -> `projects.project_id`
- `vendor_id` -> `vendors.vendor_id`

**Known column values:**
- `trade` in ('Concrete Work', 'Demolition', 'Fire Alarm', 'Fire Protection', 'Instrumentation & Controls', 'Low Voltage / Data', 'Mechanical — HVAC', 'Security & Access Control', 'Solar / PV', 'TAB')
- `status` in ('Active', 'Complete', 'Draft', 'Terminated')

### `submittals`  (320 rows)
- Primary key: `submittal_id`

| Column | Type | Nullable |
|---|---|---|
| `submittal_id` | integer | NO |
| `project_id` | integer | NO |
| `submittal_number` | varchar(20) | YES |
| `spec_section` | varchar(80) | YES |
| `description` | text | YES |
| `vendor_id` | integer | YES |
| `submitted_date` | date | YES |
| `required_by_date` | date | YES |
| `reviewed_date` | date | YES |
| `status` | varchar(30) | YES |
| `reviewer_id` | integer | YES |
| `notes` | text | YES |

**Foreign keys:**
- `project_id` -> `projects.project_id`
- `reviewer_id` -> `employees.employee_id`
- `vendor_id` -> `vendors.vendor_id`

**Known column values:**
- `status` in ('Approved', 'Approved As Noted', 'Pending', 'Rejected', 'Resubmit', 'Under Review')

### `timesheets`  (500 rows)
- Primary key: `timesheet_id`

| Column | Type | Nullable |
|---|---|---|
| `timesheet_id` | integer | NO |
| `employee_id` | integer | NO |
| `project_id` | integer | NO |
| `crew_id` | integer | YES |
| `work_date` | date | NO |
| `regular_hours` | numeric(5,2) | YES |
| `overtime_hours` | numeric(5,2) | YES |
| `doubletime_hours` | numeric(5,2) | YES |
| `cost_code_id` | integer | YES |
| `cost_code_desc` | varchar(200) | YES |
| `per_diem` | numeric(8,2) | YES |
| `notes` | text | YES |
| `approved_by_id` | integer | YES |
| `approved_date` | date | YES |

**Foreign keys:**
- `approved_by_id` -> `employees.employee_id`
- `cost_code_id` -> `cost_codes.cost_code_id`
- `crew_id` -> `crews.crew_id`
- `employee_id` -> `employees.employee_id`
- `project_id` -> `projects.project_id`

### `toolbox_talks`  (330 rows)
- Primary key: `talk_id`

| Column | Type | Nullable |
|---|---|---|
| `talk_id` | integer | NO |
| `project_id` | integer | NO |
| `talk_date` | date | YES |
| `topic` | varchar(150) | YES |
| `conducted_by_id` | integer | YES |
| `attendee_count` | integer | YES |
| `duration_minutes` | integer | YES |
| `notes` | text | YES |

**Foreign keys:**
- `conducted_by_id` -> `employees.employee_id`
- `project_id` -> `projects.project_id`

### `vendors`  (50 rows)
- Primary key: `vendor_id`

| Column | Type | Nullable |
|---|---|---|
| `vendor_id` | integer | NO |
| `vendor_name` | varchar(200) | NO |
| `vendor_type` | varchar(50) | YES |
| `trade_specialty` | varchar(100) | YES |
| `contact_name` | varchar(150) | YES |
| `contact_email` | varchar(200) | YES |
| `contact_phone` | varchar(50) | YES |
| `address` | varchar(500) | YES |
| `city` | varchar(100) | YES |
| `state` | varchar(10) | YES |
| `region_id` | integer | YES |
| `insurance_expiry` | date | YES |
| `insurance_amount` | numeric(14,2) | YES |
| `is_approved` | boolean | YES |
| `performance_rating` | numeric(3,1) | YES |
| `is_active` | boolean | YES |

**Foreign keys:**
- `region_id` -> `regions.region_id`

**Known column values:**
- `vendor_type` in ('Equipment Rental', 'Maintenance', 'Material Supplier', 'Subcontractor')
- `trade_specialty` in ('Access Control', 'Civil', 'Controls', 'Demolition', 'Fire Alarm', 'Fire Protection', 'HVAC', 'Instrumentation', 'Low Voltage', 'Mechanical', 'Security', 'Solar', 'Solar/Wind', 'Specialty Electrical', 'Switchgear', 'TAB')

### `warranties`  (220 rows)
- Primary key: `warranty_id`

| Column | Type | Nullable |
|---|---|---|
| `warranty_id` | integer | NO |
| `project_id` | integer | NO |
| `vendor_id` | integer | YES |
| `warranty_type` | varchar(80) | YES |
| `description` | text | YES |
| `equipment_covered` | varchar(255) | YES |
| `start_date` | date | YES |
| `end_date` | date | YES |
| `warranty_value` | numeric(14,2) | YES |
| `contact_name` | varchar(150) | YES |
| `contact_phone` | varchar(50) | YES |
| `contact_email` | varchar(200) | YES |
| `status` | varchar(20) | YES |

**Foreign keys:**
- `project_id` -> `projects.project_id`
- `vendor_id` -> `vendors.vendor_id`

**Known column values:**
- `warranty_type` in ('Equipment Manufacturer', 'Labor Warranty', 'Material Warranty', 'Subcontractor Warranty', 'System Warranty')
- `status` in ('Active', 'Claimed', 'Expired')

### `work_activities`  (420 rows)
- Primary key: `activity_id`

| Column | Type | Nullable |
|---|---|---|
| `activity_id` | integer | NO |
| `project_id` | integer | NO |
| `activity_code` | varchar(50) | YES |
| `activity_name` | varchar(150) | YES |
| `phase` | varchar(50) | YES |
| `planned_start` | date | YES |
| `planned_finish` | date | YES |
| `actual_start` | date | YES |
| `actual_finish` | date | YES |
| `budgeted_hours` | numeric(10,1) | YES |
| `actual_hours` | numeric(10,1) | YES |
| `percent_complete` | numeric(5,2) | YES |
| `predecessor_id` | integer | YES |
| `cost_code_id` | integer | YES |
| `status` | varchar(30) | YES |

**Foreign keys:**
- `cost_code_id` -> `cost_codes.cost_code_id`
- `predecessor_id` -> `work_activities.activity_id`
- `project_id` -> `projects.project_id`

**Known column values:**
- `phase` in ('Above Ceiling', 'Closeout', 'Finish', 'Rough-In', 'Startup & Testing', 'Underground')
- `status` in ('Complete', 'In Progress', 'Not Started', 'On Hold')
