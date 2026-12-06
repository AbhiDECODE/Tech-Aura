# TECH AURA — AI Business Operating System

TECH AURA is a multi-tenant SaaS Business Operating System unifying operations, financial management, HR, CRM, marketing, project delivery, and AI agents.

## Monorepo Layout

- `apps/web`: Next.js App Router frontend (TypeScript, Tailwind CSS, shadcn/ui, Supabase Auth & Storage).
- `apps/api`: Python FastAPI multi-tenant REST API with PostgreSQL + SQLAlchemy + Alembic + Redis.
- `apps/worker`: Redis-backed async background worker (`arq`) for agent jobs and scheduled tasks.
- `packages/types`: Shared TypeScript domain contracts (`@techaura/types`).
- `packages/config`: Shared module registry and RBAC permission matrix (`@techaura/config`).
- `packages/ui`: Shared React UI primitives (`@techaura/ui`).
- `packages/ai-sdk`: Shared TypeScript AI provider abstraction (`@techaura/ai-sdk`).
- `packages/ai-engine`: Shared Python AI model provider abstraction (`techaura-ai-engine`).
- `docs/`: Architecture, PRD, database, API, security, roadmap, and development documentation.

## Quick Start

1. Copy environment template: `cp .env.example .env`
2. Start local stack: `docker compose up --build`
3. See [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) for local non-Docker workflows and verification commands.

## Screenshots Showcase

|                        Landing Page                        |                    Executive Dashboard                    |
| :--------------------------------------------------------: | :-------------------------------------------------------: |
| ![TECH AURA Landing Page](docs/screenshots/01-landing.png) | ![Executive Dashboard](docs/screenshots/03-dashboard.png) |

|                      AI Command Centre                       |                  Multi-Agent Fleet                   |
| :----------------------------------------------------------: | :--------------------------------------------------: |
| ![AI Command Centre](docs/screenshots/04-command-centre.png) | ![Multi-Agent Fleet](docs/screenshots/05-agents.png) |

|                AURAFLOW Visual Automation Studio                |                       Integration Hub                       |
| :-------------------------------------------------------------: | :---------------------------------------------------------: |
| ![AURAFLOW Studio](docs/screenshots/06-auraflow-automation.png) | ![Integration Hub](docs/screenshots/07-integration-hub.png) |

|                  Authentication                  |                 Mobile Responsive (`390x844`)                 |
| :----------------------------------------------: | :-----------------------------------------------------------: |
| ![Authentication](docs/screenshots/02-login.png) | ![Mobile Dashboard](docs/screenshots/08-mobile-dashboard.png) |
