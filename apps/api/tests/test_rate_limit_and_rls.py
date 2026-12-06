import os

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.api.deps import get_rate_limiter
from app.core.rate_limit import RateLimiter
from app.main import create_app
from tests.conftest import FakeRedisCounter


class FailingRedisCounter:
    async def incr(self, _key: str) -> int:
        raise ConnectionError("Redis offline")

    async def expire(self, _key: str, _seconds: int) -> bool:
        return False

    async def ttl(self, _key: str) -> int:
        return -1


@pytest.mark.asyncio
async def test_rate_limiter_enforces_429_and_headers() -> None:
    app = create_app()
    limiter = RateLimiter(redis_client=FakeRedisCounter(), limit=2, window_seconds=60)
    app.dependency_overrides[get_rate_limiter] = lambda: limiter

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as ac:
        r1 = await ac.get("/api/v1/users/me")
        r2 = await ac.get("/api/v1/users/me")
        r3 = await ac.get("/api/v1/users/me")

    # First two requests reach auth layer (401), third is blocked by rate limiter (429)
    assert r1.status_code == 401
    assert r1.headers.get("X-RateLimit-Remaining") == "1"
    assert r2.status_code == 401
    assert r2.headers.get("X-RateLimit-Remaining") == "0"
    assert r3.status_code == 429
    assert r3.json()["error"]["code"] == "rate_limit_exceeded"
    assert r3.headers.get("Retry-After") == "60"


@pytest.mark.asyncio
async def test_rate_limiter_fails_closed_when_redis_unavailable() -> None:
    app = create_app()
    limiter = RateLimiter(redis_client=FailingRedisCounter(), limit=10, window_seconds=60)
    app.dependency_overrides[get_rate_limiter] = lambda: limiter

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as ac:
        res = await ac.get("/api/v1/users/me")

    assert res.status_code == 503
    assert res.json()["error"]["code"] == "rate_limit_backend_unavailable"


@pytest.mark.asyncio
@pytest.mark.skipif(
    not os.environ.get("TEST_DATABASE_URL", "").startswith("postgresql"),
    reason="PostgreSQL RLS policy verification requires TEST_DATABASE_URL=postgresql+asyncpg://...",
)
async def test_postgresql_rls_policies_configured_on_org_tables() -> None:
    engine = create_async_engine(os.environ["TEST_DATABASE_URL"])
    try:
        async with engine.connect() as conn:
            result = await conn.execute(
                text(
                    "SELECT tablename, policyname FROM pg_policies "
                    "WHERE schemaname = 'public'"
                )
            )
            policies = {(row[0], row[1]) for row in result.fetchall()}
            expected = {
                ("roles", "roles_org_isolation"),
                ("role_permissions", "role_permissions_org_isolation"),
                ("departments", "departments_org_isolation"),
                ("organization_memberships", "organization_memberships_org_isolation"),
                ("documents", "documents_org_isolation"),
                ("audit_logs", "audit_logs_org_isolation"),
                ("agent_runs", "agent_runs_org_isolation"),
            }
            assert expected.issubset(policies)
    finally:
        await engine.dispose()
