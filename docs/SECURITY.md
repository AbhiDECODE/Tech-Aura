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
