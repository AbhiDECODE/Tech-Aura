# Product & Engineering Roadmap — TECH AURA

## Phase 0 — Repository & Platform Foundation (Current)

- Monorepo setup (`apps/web`, `apps/api`, `apps/worker`, `packages/*`).
- Strict TypeScript, ESLint, Prettier, Ruff, mypy, and pytest configurations.
- Core multi-tenant PostgreSQL schema (`tenants`, `tenant_memberships`, `audit_logs`, `agent_runs`) with RLS policies.
- Supabase Auth & Storage scaffolding and provider-agnostic AI engine (`mock`, `openai`, `anthropic`, `gemini`).
- Docker Compose development stack and GitHub Actions CI.

## Phase 1 — Identity, Tenant Provisioning & Core OS Shell

- Live Supabase Auth sign-up/sign-in flows, magic links, and SSO hooks.
- Tenant onboarding wizard, workspace switcher, and RBAC team invitations.
- App Shell navigation, command palette, notification center, and audit log viewer.

## Phase 2 — Operations Core & Project Delivery

- SOP workflow builder and approval queues.
- Project boards, milestones, task assignments, and cross-module activity feeds.
- Async worker notifications and scheduled SLA checks via `apps/worker`.

## Phase 3 — CRM & Marketing Studio

- Accounts, contacts, deal stages, and pipeline analytics.
- Campaign planner, attribution tracking, and AI-assisted content drafting.

## Phase 4 — Financial Management & HR

- Chart of accounts, invoicing, expense approvals, and cashflow dashboards.
- Employee directory, onboarding workflows, and leave approvals.

## Phase 5 — Autonomous AI Agent Workforce & Enterprise Scale

- Multi-step tool-calling AI agents with human-in-the-loop approval gates.
- Tenant-scoped vector retrieval (`pgvector`), token metering, and SOC 2 compliance exports.
