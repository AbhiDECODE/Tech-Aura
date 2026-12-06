# Security Architecture & Controls — TECH AURA

## 1. Fail-Closed Authentication

- Supabase JWTs are verified via PyJWT (`HS256`, required `sub` and `exp`, `aud=authenticated`) in `apps/api/app/core/security.py`.
- Missing `SUPABASE_JWT_SECRET` fails closed with `503 Service Unavailable`.
- Missing, malformed, or expired tokens return `401 Unauthorized`.
- Deactivated users (`users.is_active = false`) are rejected with `403 Forbidden`.

## 2. Server-Resolved Multi-Tenancy (Zero Client Trust)

- Client-supplied `X-Organization-Id` headers are **never** trusted directly.
- `get_organization_context` queries `organization_memberships` joined with `organizations` and `roles` for `(user_id, organization_id, status='active')`. Any mismatch returns `403 Forbidden`.
- Once resolved, PostgreSQL session context is bound via `set_config('app.current_organization_id', :organization_id, true)` and enforced by `FORCE ROW LEVEL SECURITY` policies.
- Composite foreign keys (`(organization_id, role_id)`, `(organization_id, department_id)`) enforce at the relational level that records cannot be linked across organizations.

## 3. Configurable Least-Privilege RBAC

Eight default system roles are seeded per organization on creation:
`owner`, `admin`, `ceo`, `department_manager`, `finance_manager`, `hr_manager`, `sales_manager`, and `employee`.

- `employee` receives minimal read/AI permissions (`organization:read`, `departments:read`, `documents:read`, `ai:invoke`).
- Non-owners cannot create roles or modify permissions to grant permissions they do not hold (`privilege_escalation_denied`), cannot assign the `owner` role, and cannot modify `owner` system role permissions (`protected_system_role`).
- The last active `owner` membership cannot be demoted, suspended, or removed.

## 4. Rate Limiting, Audit Trail & Logging

- **Rate Limiting**: `apps/api/app/core/rate_limit.py` uses Redis counters (`INCR` + `EXPIRE` + `TTL`), returning `429 Too Many Requests` with `Retry-After` on overflow and failing closed (`503`) when the Redis backend is unavailable.
- **Audit Logging**: `audit_logs` records `organization_id`, `actor_user_id`, `action`, `resource_type`, `resource_id`, `request_id`, `ip_address`, and `metadata_json` inside the mutating database transaction.
- **Structured Logging**: Single-line JSON logs include `request_id`, `user_id`, `organization_id`, `method`, `path`, `status_code`, and `duration_ms`.

## 5. Multi-Agent AI Security Controls

- **Zero Arbitrary Database / Shell / SQL Access**: Agents only invoke pre-registered tools in `apps/api/app/modules/ai_agents/tools.py` validated by strict Pydantic schemas (`extra="forbid"`). No SQL generator, shell tool, or raw DB query tool exists.
- **Per-Agent & Per-Tool RBAC**: Each of the 9 agents requires its domain entry permission (`analytics:read`, `hr:read`, `finance:read`, `crm:read`, etc.), and every tool verifies its own `required_permission` (for example, `read_hr_payroll_summary` requires `hr:write` even inside `hr_agent`).
- **Human Approval Gate for Sensitive Writes**: Write tools (`propose_approval_request`, `propose_expense_approval`, `draft_support_ticket_reply`) never execute autonomously during orchestration. They persist a `pending` record in `ai_approval_requests` and execute only when an authorized user holding `required_permission` approves via `POST /api/v1/ai-platform/approvals/{id}/decide`.
- **Prompt Injection Defense & Untrusted RAG Framing**: `techaura_ai.safety.detect_prompt_injection` blocks injection payloads before tool execution or LLM completion, logs the attempt in `ai_executions` and `audit_logs`, and wraps retrieved RAG chunks inside explicit `[UNTRUSTED_RETRIEVED_CONTEXT]` delimiters.
- **Cross-Organization Isolation**: Agent configs, conversations, knowledge bases, vector chunks, execution logs, and approval requests are strictly scoped by server-resolved `organization_id`, composite foreign keys, and PostgreSQL `FORCE ROW LEVEL SECURITY`.

## 6. AURAFLOW Automation Security Controls

- **Zero Arbitrary User Code Execution**: `apps/api/app/modules/workflows/validator.py` rejects `code`, `script`, `eval`, `exec`, `python`, `shell`, `command`, and `subprocess` keys across all node configs. `conditional_branch` and `data_transformation` run declarative operator allowlists only.
- **DAG & SSRF Guardrails**: Graph validation forbids cycles, incoming edges to triggers, outgoing edges from `end_workflow`, and private/loopback/link-local IP targets on `api_request` nodes.
- **Idempotency & Quotas**: `(organization_id, idempotency_key)` prevents duplicate runs, and `workflow_usage_quotas` caps monthly executions per tenant with `429` enforcement.
- **Human Approval Gates & Audit Trail**: `human_approval` nodes pause execution until an authenticated member holding `required_permission` approves, with full `audit_logs` records for triggers, emails, notifications, cancellations, approvals, and dead-letter replays.

## 7. Integration Hub Security Controls

- **Encrypted Token Vault (Zero Browser Secrets)**: All OAuth access/refresh tokens, API keys, and webhook secrets are encrypted server-side using `cryptography.fernet.Fernet` (`INTEGRATIONS_ENCRYPTION_KEY`) in `apps/api/app/modules/integrations/crypto.py` and never returned in API responses or stored in frontend code. Staging/production environments fail closed (`503`) if `INTEGRATIONS_ENCRYPTION_KEY` is missing.
- **No Fake Connected Statuses**: Connections transition to `connected` only after a real upstream HTTP verification (`verify_connection`) succeeds; failures persist as `error` or `expired` with full diagnostic logs.
- **Cryptographic Webhook Validation & Replay Protection**: Inbound webhook routes verify provider HMAC-SHA256 signatures using constant-time `hmac.compare_digest` and enforce `(organization_id, connection_id, delivery_id)` uniqueness.
- **SSRF & RBAC Protection**: `GenericRestConnector` and `WebhooksConnector` block private/loopback/link-local targets via `validate_safe_external_url`, and integration operations enforce `integrations:read`, `integrations:manage`, and `integrations:execute`.
