# Development Guide — TECH AURA

## 1. Prerequisites

- **Node.js** >= 22 and **npm** >= 10
- **Python** >= 3.12 (`pip` or `uv`)
- **Docker** & **Docker Compose v2** (recommended for PostgreSQL, Redis, and full-stack orchestration)
- **Git**

## 2. Environment Setup

1. Copy root and service environment templates:
   ```bash
   cp .env.example .env
   cp apps/web/.env.example apps/web/.env.local
   cp apps/api/.env.example apps/api/.env
   cp apps/worker/.env.example apps/worker/.env
   ```
2. Populate Supabase credentials (`SUPABASE_URL`, `SUPABASE_JWT_SECRET`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`) and optional AI keys (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`). Leave `AI_DEFAULT_PROVIDER=mock` for offline development.

## 3. Running with Docker Compose

```bash
docker compose up --build
```

Services exposed locally:

- Web (`apps/web`): `http://localhost:3000`
- API (`apps/api`): `http://localhost:8000` (`http://localhost:8000/docs` in non-production)
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`

Run database migrations inside the running API container or locally:

```bash
docker compose exec api alembic upgrade head
```

## 4. Local Host Development (Without Full Docker Stack)

### TypeScript / Next.js

```bash
npm install
npm run typecheck
npm run lint
npm run format:check
npm run build
npm run dev:web
```

### Python API, Worker & AI Engine

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e "./packages/ai-engine[dev]" -e "./apps/api[dev]" -e "./apps/worker[dev]"

ruff check apps/api apps/worker packages/ai-engine
mypy apps/api/app apps/worker/worker packages/ai-engine/techaura_ai
pytest
```

Start API and Worker locally:

```bash
uvicorn app.main:app --app-dir apps/api --reload --port 8000
arq worker.main.WorkerSettings
```
