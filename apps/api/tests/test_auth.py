from datetime import timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.domain.models import User
from tests.conftest import make_jwt


@pytest.mark.asyncio
async def test_missing_token_returns_401(client: AsyncClient) -> None:
    res = await client.get("/api/v1/users/me")
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "missing_token"


@pytest.mark.asyncio
async def test_invalid_signature_returns_401(client: AsyncClient) -> None:
    bad_token = make_jwt(
        sub="supa_bad",
        email="bad@techaura.dev",
        secret="wrong-secret-key-at-least-32-chars",
    )
    res = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {bad_token}"},
    )
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "invalid_token"


@pytest.mark.asyncio
async def test_expired_jwt_returns_401(client: AsyncClient) -> None:
    expired = make_jwt(
        sub="supa_exp",
        email="exp@techaura.dev",
        expires_delta=timedelta(minutes=-5),
    )
    res = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {expired}"},
    )
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "invalid_token"


@pytest.mark.asyncio
async def test_unprovisioned_user_cannot_access_protected_routes(client: AsyncClient) -> None:
    token = make_jwt(sub="supa_unprov", email="unprov@techaura.dev")
    res = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "user_not_provisioned"


@pytest.mark.asyncio
async def test_sync_and_deactivated_user_rejected(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    token = make_jwt(sub="supa_active", email="active@techaura.dev", full_name="Active User")
    sync_res = await client.post(
        "/api/v1/users/sync",
        json={},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert sync_res.status_code == 200
    assert sync_res.json()["email"] == "active@techaura.dev"

    async with db_session_factory() as session:
        user = (
            await session.execute(select(User).where(User.supabase_user_id == "supa_active"))
        ).scalar_one()
        user.is_active = False
        await session.commit()

    me_res = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_res.status_code == 403
    assert me_res.json()["error"]["code"] == "user_inactive"
