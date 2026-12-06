import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.domain.models import Organization, OrganizationMembership, Role, User
from app.services import organization_service
from tests.conftest import make_jwt


@pytest.mark.asyncio
async def test_failed_organization_creation_rolls_back_atomically(
    db_session_factory: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def _boom(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("Simulated audit write failure")

    monkeypatch.setattr(organization_service, "record_audit_event", _boom)

    async with db_session_factory() as session:
        user = User(supabase_user_id="supa_tx", email="tx@acme.dev", full_name="Tx User")
        session.add(user)
        await session.commit()

        with pytest.raises(RuntimeError, match="Simulated audit write failure"):
            await organization_service.create_organization_with_owner(
                session,
                creator=user,
                name="Atomic Rollback Org",
                slug="atomic-rollback-org",
            )
            await session.commit()

        await session.rollback()

    async with db_session_factory() as verify_session:
        orgs = (await verify_session.execute(select(Organization))).scalars().all()
        roles = (await verify_session.execute(select(Role))).scalars().all()
        memberships = (await verify_session.execute(select(OrganizationMembership))).scalars().all()
        assert orgs == []
        assert roles == []
        assert memberships == []


@pytest.mark.asyncio
async def test_audit_log_records_organization_and_department_events(
    client: AsyncClient,
) -> None:
    token = make_jwt(sub="supa_aud", email="auditor@acme.dev")
    await client.post(
        "/api/v1/organizations",
        json={"name": "Audited Org", "slug": "audited-org"},
        headers={"Authorization": f"Bearer {token}"},
    )
    await client.post(
        "/api/v1/departments",
        json={"code": "HR", "name": "People Ops"},
        headers={"Authorization": f"Bearer {token}"},
    )

    logs_res = await client.get(
        "/api/v1/audit-logs",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert logs_res.status_code == 200
    actions = {row["action"] for row in logs_res.json()}
    assert "organization.created" in actions
    assert "department.created" in actions
