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

## 6. Multi-Agent AI Infrastructure (`0009_ai_agent_platform`)

All 8 tables enforce `organization_id` ownership, composite foreign keys across `conversations -> messages/executions -> tool_executions -> approvals` and `knowledge_bases -> document_chunks`, plus PostgreSQL `ENABLE/FORCE ROW LEVEL SECURITY`:

- `ai_agent_configs`: Per-organization configuration for all 9 core agents (`aura_orchestrator`, `ceo_agent`, `hr_agent`, `finance_agent`, `sales_agent`, `marketing_agent`, `operations_agent`, `support_agent`, `analytics_agent`), including provider, model, temperature, timeout, retry policy, system prompt, and allowlisted tools.
- `ai_conversations`: Tenant- and user-scoped multi-turn AI session metadata.
- `ai_messages`: Ordered conversation turn history (`user`, `assistant`, `system`, `tool`) referencing `(organization_id, conversation_id)`.
- `ai_knowledge_bases`: Tenant RAG knowledge repositories scoped by department (`company`, `finance`, `hr`, etc.).
- `ai_document_chunks`: Embedded vector chunks (`embedding_json`), token counts, and prompt-injection safety flags referencing `(organization_id, knowledge_base_id)`.
- `ai_executions`: Immutable execution traces recording selected agent, intent, 11-step plan, RAG chunk IDs, structured output, token/cost/latency metrics, retry attempts, and failure reasons.
- `ai_tool_executions`: Individual tool invocation logs with permission requirement, write-action indicator, and execution/block/denial status.
- `ai_approval_requests`: Human-in-the-loop approval queue gating all write-capable agent tool invocations prior to execution.

## 7. AURAFLOW Visual Automation (`0010_auraflow_automation`)

All 7 workflow tables enforce `organization_id` ownership, composite foreign keys (`workflows -> workflow_versions -> workflow_executions -> workflow_step_logs -> workflow_approvals/workflow_dead_letters`), and PostgreSQL `ENABLE/FORCE ROW LEVEL SECURITY`:

- `workflows`: Workflow definition header, active toggle, trigger classification, cron schedule, database event key, hashed webhook secret (`webhook_token_hash`), and active version pointer.
- `workflow_versions`: Immutable versioned DAG snapshots (`nodes_json`, `edges_json`, retry/backoff/timeout `settings_json`).
- `workflow_usage_quotas`: Monthly per-organization limits (`max_workflows`, `max_monthly_executions`, `executions_used`).
- `workflow_executions`: Runtime execution state separated from design, enforcing `(organization_id, idempotency_key)` uniqueness, cancellation flags, attempt counts, and persisted step context.
- `workflow_step_logs`: Per-node execution, retry, pause, duration, and error records.
- `workflow_approvals`: Human Approval gate queue suspending workflow execution until authorized approval/rejection.
- `workflow_dead_letters`: Dead-letter queue capturing failed runs after retry exhaustion for inspection and replay.

## 8. Integration Hub (`0011_integration_hub`)

All 4 tables enforce `organization_id` ownership, composite foreign keys (`integration_connections -> oauth_states / webhook_events / logs`), and PostgreSQL `ENABLE/FORCE ROW LEVEL SECURITY`:

- `integration_connections`: Per-organization provider config, requested OAuth scopes, Fernet-encrypted `encrypted_credentials`, masked `credential_hint`, verified connection status, and call/webhook counters.
- `integration_oauth_states`: Single-use SHA-256 hashed OAuth2 CSRF `state` records with expiration timestamps.
- `integration_webhook_events`: Inbound webhook events with HMAC signature status and `(organization_id, connection_id, delivery_id)` replay protection.
- `integration_logs`: Outbound API and webhook execution logs with HTTP status, retry attempts, latency, and error traces.
