# System Architecture — TECH AURA

## 1. High-Level Topology

TECH AURA adopts a modular monorepo combining a TypeScript/Next.js frontend with Python FastAPI services and asynchronous Redis workers.

```
Browser / Client
   │
   ▼
apps/web (Next.js App Router, Tailwind CSS, shadcn/ui, Supabase Auth SSR)
   │  HTTPS + Bearer JWT + optional X-Organization-Id
   ▼
apps/api (Python FastAPI, Pydantic v2, SQLAlchemy Async, Supabase JWT + DB Membership Guard)
   ├──► PostgreSQL 16 (Organizations, Users, RBAC, Departments, Audit Logs + FORCE RLS)
   ├──► Supabase Storage (Organization-prefixed object keys)
   ├──► packages/ai-engine (OpenAI / Anthropic / Gemini / Mock providers)
   └──► Redis 7 (Rate limiting + ARQ job queue)
           │
           ▼
     apps/worker (ARQ async worker pool + packages/ai-engine)
```

## 2. Backend Layering (`apps/api`)

| Layer               | Location                | Responsibility                                                                                            |
| ------------------- | ----------------------- | --------------------------------------------------------------------------------------------------------- |
| Core Infrastructure | `app/core/`             | Settings, exceptions, structured JSON logging, Redis, rate limiter, DB/RLS, RBAC, JWT/membership security |
| Domain Models       | `app/domain/models.py`  | SQLAlchemy 2.0 ORM models with composite cross-tenant FKs                                                 |
| Validation Schemas  | `app/schemas/domain.py` | Strict Pydantic v2 request/response contracts                                                             |
| Domain Services     | `app/services/`         | Transactional business logic, cross-org checks, audit logging, job enqueuing                              |
| Versioned Routers   | `app/api/v1/`           | `/api/v1` endpoints with `require_permission(...)` guards and OpenAPI schemas                             |
| Migrations          | `alembic/`              | Async Alembic environment and `0001_organization_foundation.py`                                           |
