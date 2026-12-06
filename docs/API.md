# API Specification — TECH AURA

## 1. Base URL, Versioning & Headers

- **Base URL**: `http://localhost:8000`
- **Version Prefix**: `/api/v1`
- **Response Headers**: Every response includes `X-API-Version: 1`, `X-Request-Id`, and rate-limited endpoints include `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`.
- **Interactive OpenAPI Docs**: `/docs` and `/redoc` (disabled when `ENVIRONMENT=production`).

## 2. Standard Error Envelope

All errors (`AppError`, Pydantic `RequestValidationError`, `HTTPException`, unhandled `500`) return:

```json
{
  "error": {
    "code": "insufficient_permissions",
    "message": "Insufficient permissions: 'departments:manage' is required.",
    "request_id": "9d81a2...",
    "details": { "required_permission": "departments:manage", "role": "employee" }
  }
}
```

## 3. Authentication & Organization Context

- Supply `Authorization: Bearer <supabase-jwt>`.
- Supply optional `X-Organization-Id: <org-id>` to select among organizations where the user holds an **active** membership. Client headers without a matching active `OrganizationMembership` row are rejected with `403 Forbidden`.

## 4. Endpoints (`/api/v1`)

### Health

- `GET /health/live` — Liveness probe.
- `GET /health/ready` — Readiness probe verifying PostgreSQL and Redis.

### Users

- `POST /users/sync` — Provision/sync local `User` from verified Supabase JWT claims.
- `GET /users/me` — Read authenticated user profile.
- `PATCH /users/me` — Update authenticated user `full_name`.
- `GET /users` — List active users in current organization (`users:read`).

### Organizations

- `POST /organizations` — Atomically create organization, seed 8 default roles + permissions, assign creator as `owner`, and record audit log.
- `GET /organizations` — List organizations where caller holds active membership.
- `GET /organizations/context` — Return resolved `OrganizationContext` and granted permissions.
- `GET /organizations/current` — Read active organization (`organization:read`).
- `PATCH /organizations/current` — Update active organization (`organization:manage`).

### Memberships

- `GET /memberships` — List organization memberships (`memberships:read`).
- `POST /memberships` — Add active user with role and optional department in current org (`memberships:manage`).
- `PATCH /memberships/{membership_id}` — Update role, department, or status (`memberships:manage`).
- `DELETE /memberships/{membership_id}` — Remove membership (`memberships:manage`; protects last active Owner).

### Roles & Permissions

- `GET /permissions` — List global permission catalog (`roles:read`).
- `GET /roles` — List organization roles and granted permissions (`roles:read`).
- `POST /roles` — Create custom organization role (`roles:manage`, prevents privilege escalation).
- `PUT /roles/{role_id}/permissions` — Replace role permissions (`roles:manage`, `owner` role protected).

### Departments

- `GET /departments` — List organization departments (`departments:read`).
- `POST /departments` — Create department with optional same-org parent (`departments:manage`).
- `PATCH /departments/{department_id}` — Update department (`departments:manage`).
- `DELETE /departments/{department_id}` — Delete department (`departments:manage`).

### Documents, Audit Logs, Jobs & AI

- `GET /documents` (`documents:read`), `POST /documents` (`documents:write`) — Tenant-scoped document metadata prefixed `<organization_id>/<object_path>`.
- `GET /audit-logs` (`audit:read`) — Paginated organization audit trail.
- `GET /jobs/agent-runs` (`jobs:read`), `GET /jobs/agent-runs/{run_id}` (`jobs:read`), `POST /jobs/agent-runs` (`jobs:enqueue`) — Enqueue async `arq` Redis background jobs.
- `GET /ai/providers` (`ai:invoke`), `POST /ai/complete` (`ai:invoke`) — Provider-agnostic AI completion gateway.

## 5. Business Module Endpoints (`/api/v1`)

### HR Management (`/hr`, permissions: `hr:read`, `hr:write`)

- `GET /hr/employees`, `POST /hr/employees`
- `GET /hr/openings`, `POST /hr/openings`, `GET /hr/candidates`, `POST /hr/candidates`
- `GET /hr/attendance`, `POST /hr/attendance`
- `GET /hr/leave-requests`, `POST /hr/leave-requests`, `PATCH /hr/leave-requests/{leave_id}/decision`
- `GET /hr/payroll`, `POST /hr/payroll`
- `GET /hr/documents`, `POST /hr/documents`
- `GET /hr/performance`, `POST /hr/performance`

### Finance (`/finance`, permissions: `finance:read`, `finance:write`, `finance:approve`)

- `GET /finance/summary` (AR, AP, Cash Inflow/Outflow, Net Cash Flow, Budget totals)
- `GET /finance/vendors`, `POST /finance/vendors`, `GET /finance/customers`, `POST /finance/customers`
- `GET /finance/invoices`, `POST /finance/invoices`
- `GET /finance/expenses`, `POST /finance/expenses`, `PATCH /finance/expenses/{expense_id}/approve`
- `GET /finance/payments`, `POST /finance/payments`
- `GET /finance/budgets`, `POST /finance/budgets`

### CRM (`/crm`, permissions: `crm:read`, `crm:write`)

- `GET /crm/leads`, `POST /crm/leads`, `GET /crm/contacts`, `POST /crm/contacts`
- `GET /crm/pipelines`, `POST /crm/pipelines`
- `GET /crm/deals`, `POST /crm/deals`, `PATCH /crm/deals/{deal_id}/stage`
- `GET /crm/follow-ups`, `POST /crm/follow-ups`
- `GET /crm/quotations`, `POST /crm/quotations`
- `GET /crm/interactions`, `POST /crm/interactions`

### Marketing (`/marketing`, permissions: `marketing:read`, `marketing:write`)

- `GET /marketing/campaigns`, `POST /marketing/campaigns`, `PATCH /marketing/campaigns/{campaign_id}/metrics`
- `GET /marketing/content`, `POST /marketing/content`
- `GET /marketing/assets`, `POST /marketing/assets`
- `GET /marketing/emails`, `POST /marketing/emails`

### Operations (`/operations`, permissions: `operations:read`, `operations:write`)

- `GET /operations/projects`, `POST /operations/projects`
- `GET /operations/milestones`, `POST /operations/milestones`
- `GET /operations/tasks`, `POST /operations/tasks`, `PATCH /operations/tasks/{task_id}/status`
- `POST /operations/assignments`, `GET /operations/workload`
- `GET /operations/approvals`, `POST /operations/approvals`, `PATCH /operations/approvals/{approval_id}/decision`

### Customer Support (`/support`, permissions: `support:read`, `support:write`)

- `GET /support/sla-summary`
- `GET /support/tickets`, `POST /support/tickets`, `PATCH /support/tickets/{ticket_id}/resolve`
- `GET /support/tickets/{ticket_id}/messages`, `POST /support/tickets/{ticket_id}/messages`
- `GET /support/kb`, `POST /support/kb`
- `GET /support/escalations`, `POST /support/escalations`

### Analytics (`/analytics`, permissions: `analytics:read`, `analytics:export`)

- `GET /analytics/kpis?department_id=...`
- `GET /analytics/departments`
- `GET /analytics/reports`, `POST /analytics/reports`
- `GET /analytics/export` (CSV attachment)
