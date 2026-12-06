# Product Requirements Document (PRD) — TECH AURA

## 1. Vision & Objective

TECH AURA is a multi-tenant AI Business Operating System designed to unify seven core operational pillars into a single, event-driven, AI-assisted SaaS platform:

1. **Operations Core** — SOP automation, approvals, vendor workflows, and operational telemetry.
2. **Financial Management** — General ledger, invoicing, expense approvals, and cashflow forecasting.
3. **People & HR** — Employee directory, onboarding checklists, leave management, and role assignments.
4. **CRM & Revenue** — Accounts, contacts, deal pipelines, and customer health tracking.
5. **Marketing Studio** — Campaign planning, attribution tracking, and content orchestration.
6. **Project Delivery** — Cross-functional roadmaps, sprint tasks, milestones, and capacity planning.
7. **AI Agent Workforce** — Provider-agnostic AI agents operating strictly within tenant boundaries with full audit logging.

## 2. Target Personas

- **Workspace Owner / Executive**: Requires unified cross-module KPI visibility, billing control, and governance policies.
- **Department Manager (Ops, Finance, HR, Sales, Marketing, Delivery)**: Needs domain workflows plus AI co-pilots that synthesize cross-department signals.
- **Team Member**: Executes daily tasks, approvals, CRM updates, and project deliverables inside a single workspace.
- **Platform Administrator / Auditor**: Manages RBAC, security posture, and immutable audit trails.

## 3. Core Multi-Tenancy Requirements

- Every organization operates inside an isolated **Tenant** (`tenants`) boundary.
- Users belong to one or more tenants via **Tenant Memberships** (`tenant_memberships`) with explicit workspace roles (`owner`, `admin`, `manager`, `member`, `viewer`).
- Data isolation is enforced at both the API authorization layer and PostgreSQL Row-Level Security (RLS) layer.
- File storage in Supabase Storage uses tenant-prefixed paths (`<tenant_id>/<object_path>`).

## 4. Non-Functional Requirements

- **Security**: Zero hardcoded secrets, Supabase JWT verification, RBAC permission checks, RLS enforcement, and immutable audit logs.
- **Modularity**: Clean separation between Next.js UI (`apps/web`), FastAPI service (`apps/api`), Redis workers (`apps/worker`), and shared packages (`packages/*`).
- **AI Provider Independence**: Business modules invoke AI through `@techaura/ai-sdk` (TypeScript) and `techaura-ai-engine` (Python) without vendor lock-in.
- **Observability**: Structured JSON logs with `tenant_id` and `correlation_id`, plus `/api/v1/health/live` and `/api/v1/health/ready` probes.

## 5. Phase 0 Scope Boundaries

Phase 0 delivers the production-ready repository foundation, shared contracts, auth/RLS scaffolding, Docker environment, CI pipeline, and documentation. Domain-specific CRUD workflows for Finance, HR, CRM, Marketing, and Projects are intentionally deferred to subsequent roadmap phases.
