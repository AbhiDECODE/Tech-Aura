# Production Operations, DR & Incident Response Runbook — TECH AURA

## 1. Production Environment Checklist

All variables below MUST be set before launching in `staging` or `production`:

- `ENVIRONMENT=production`
- `DATABASE_URL` (PostgreSQL 16+ over TLS `sslmode=require`, non-superuser application role so RLS applies!)
- `REDIS_URL` (Redis 7+ over TLS `rediss://...` with ACL auth)
- `SUPABASE_URL`, `SUPABASE_JWT_SECRET`, `SUPABASE_SERVICE_ROLE_KEY`
- `INTEGRATIONS_ENCRYPTION_KEY` (32-byte URL-safe base64 Fernet key generated via `Fernet.generate_key()`)
- `CORS_ORIGINS=["https://app.yourdomain.com"]`
- `AI_DEFAULT_PROVIDER` and provider API keys (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`)
- `SENTRY_DSN` for exception capture

## 2. HTTPS, Edge TLS & Security Headers

- Terminate TLS 1.3 at the reverse proxy / CDN (Cloudflare, AWS ALB, or Nginx) and redirect all HTTP traffic (`80`) to HTTPS (`443`).
- FastAPI (`apps/api/app/main.py`) emits `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, `Cache-Control: no-store`, and `Strict-Transport-Security` (when `ENVIRONMENT` is `staging` or `production`).
- Next.js (`apps/web/next.config.ts`) emits matching security headers and `Content-Security-Policy` with `frame-ancestors 'none'`.

## 3. Database Migrations, Backup & Restore Drill

```bash
# Apply migrations safely
cd apps/api
alembic upgrade head

# Create verified backup
DATABASE_URL="$PROD_PG_URL" ./infra/postgres/backup.sh

# Test restore into staging verification DB
TARGET_DATABASE_URL="$STAGING_PG_URL" ./infra/postgres/restore.sh ./backups/techaura_YYYYMMDDTHHMMSSZ.dump
```

- Run automated daily snapshots (`pg_dump` custom format + WAL archiving/PITR) and verify restore into an isolated verification DB weekly.

## 4. Health Checks, Monitoring & Error Tracking

- **Liveness**: `GET /api/v1/health/live`
- **Readiness**: `GET /api/v1/health/ready` (verifies live PostgreSQL `SELECT 1` and Redis `PING`; returns `503` if degraded)
- **Metrics**: `GET /api/v1/health/metrics` (reports dependency states, version, Sentry flag)
- **Logging**: Single-line JSON logs with `request_id`, `user_id`, `organization_id`, `method`, `path`, `status_code`, `duration_ms`.

## 5. Rollback Procedure

1. Roll back application containers/images to the previous immutable release tag (`git rev-parse` / container digest).
2. Check if the latest release applied schema migrations:
   - Prefer backward-compatible additive migrations (`alembic current`).
   - Only run `alembic downgrade -1` after snapping a fresh backup via `infra/postgres/backup.sh`.
3. Flush Redis rate-limit/cache keys only if incompatible; keep ARQ workflow queue intact so in-flight jobs recover.
4. Confirm `/api/v1/health/ready` returns `200 OK` across all replicas.

## 6. Incident Response Protocol

- **Sev-1 (Auth bypass, tenant isolation leak, secret exposure, DB outage)**:
  1. Isolate affected tenant/connection via `POST /api/v1/integrations/connections/{id}/revoke` or disable compromised user (`is_active = false`).
  2. Rotate `INTEGRATIONS_ENCRYPTION_KEY` / `SUPABASE_JWT_SECRET` / API keys immediately.
  3. Capture `audit_logs`, `ai_executions`, `integration_logs`, and `workflow_executions` correlation traces via `X-Request-Id`.
  4. Execute rollback or hotfix PR through CI (`.github/workflows/ci.yml`), verify tests pass, and publish RCA within 24 hours.
