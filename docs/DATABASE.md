# Database Architecture — TECH AURA

## 1. Engine & Tooling

- **Database**: PostgreSQL 16 (`postgres:16-alpine` in Docker Compose)
- **ORM / Driver**: SQLAlchemy 2.0 Async + `asyncpg`
- **Migrations**: Alembic (`apps/api/alembic`)
- **Bootstrap Extensions**: `pgcrypto`, `uuid-ossp` (`infra/postgres/init/001_extensions.sql`)

## 2. Multi-Tenant Isolation & Referential Integrity

TECH AURA enforces multi-tenancy at three layers:

1. **Organization Ownership**: Every organization-owned entity (`roles`, `role_permissions`, `departments`, `organization_memberships`, `documents`, `audit_logs`, `agent_runs`) carries a non-null indexed `organization_id`.
2. **Cross-Organization Composite Foreign Keys**:
   - `organization_memberships` references `roles(organization_id, id)` and `departments(organization_id, id)` via composite foreign keys.
   - `role_permissions` references `roles(organization_id, id)`.
   - `departments.parent_department_id` references `departments(organization_id, id)`.
   - `documents.department_id` references `departments(organization_id, id)`.
     This prevents linking records across organizations even at the database constraint layer.
3. **PostgreSQL Row-Level Security (RLS)**:
   All 7 organization-scoped tables enable `ENABLE ROW LEVEL SECURITY` and `FORCE ROW LEVEL SECURITY` with fail-closed policies:
   ```sql
   USING (
       organization_id = NULLIF(current_setting('app.current_organization_id', true), '')
   )
   WITH CHECK (
       organization_id = NULLIF(current_setting('app.current_organization_id', true), '')
   );
   ```
   When `app.current_organization_id` is unset or empty, `NULLIF` evaluates to `NULL` and all rows are denied.

## 3. Core Schema (`0001_organization_foundation`)

- `organizations`: `id`, `slug` (unique), `name`, `plan`, `region`, `status`, timestamps.
- `users`: `id`, `supabase_user_id` (unique), `email` (unique), `full_name`, `is_active`, timestamps.
- `permissions`: global permission catalog (`code` PK, `module`, `description`).
- `roles` (RLS): `id`, `organization_id`, `slug`, `name`, `description`, `is_system`, unique `(organization_id, id)` and `(organization_id, slug)`.
- `role_permissions` (RLS): `id`, `organization_id`, `role_id`, `permission_code`.
- `departments` (RLS): `id`, `organization_id`, `code`, `name`, `description`, `parent_department_id`.
- `organization_memberships` (RLS): `id`, `organization_id`, `user_id`, `role_id`, `department_id`, `status`, unique `(organization_id, user_id)`.
- `documents` (RLS): `id`, `organization_id`, `uploaded_by_user_id`, `department_id`, `file_name`, `storage_key`, `content_type`, `size_bytes`.
- `audit_logs` (RLS): `id`, `organization_id`, `actor_user_id`, `action`, `resource_type`, `resource_id`, `request_id`, `ip_address`, `metadata_json`, `created_at`.
- `agent_runs` (RLS): `id`, `organization_id`, `requested_by_user_id`, `provider`, `model`, `status`, `job_id`, `prompt_summary`, `result_summary`.

## 4. Migration Commands

```bash
cd apps/api
alembic upgrade head
```

## 5. Business Module Migrations (`0002` – `0008`)

Every table below enforces `organization_id` ownership, composite foreign keys preventing cross-organization linking, and PostgreSQL `FORCE ROW LEVEL SECURITY` (`organization_id = NULLIF(current_setting('app.current_organization_id', true), '')`):

- `0002_hr_module`: `hr_employees`, `hr_job_openings`, `hr_candidates`, `hr_attendance_records`, `hr_leave_requests`, `hr_payroll_records`, `hr_employee_documents`, `hr_performance_reviews`.
- `0003_finance_module`: `fin_vendors`, `fin_customers`, `fin_invoices`, `fin_expenses`, `fin_payments`, `fin_budgets`.
- `0004_crm_module`: `crm_leads`, `crm_contacts`, `crm_pipelines`, `crm_deals`, `crm_follow_ups`, `crm_quotations`, `crm_interactions`.
- `0005_marketing_module`: `mkt_campaigns`, `mkt_content_items`, `mkt_assets`, `mkt_email_campaigns`.
- `0006_operations_module`: `ops_projects`, `ops_milestones`, `ops_tasks`, `ops_team_assignments`, `ops_approvals`.
- `0007_support_module`: `sup_tickets`, `sup_ticket_messages`, `sup_kb_articles`, `sup_escalations`.
- `0008_analytics_module`: `analytics_reports`.
