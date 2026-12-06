from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import set_organization_rls_context
from app.core.exceptions import ConflictError, NotFoundError
from app.core.rbac import seed_organization_roles
from app.domain.models import Organization, OrganizationMembership, Role, User
from app.services.audit_service import record_audit_event


async def create_organization_with_owner(
    session: AsyncSession,
    *,
    creator: User,
    name: str,
    slug: str,
    plan: str = "starter",
    region: str = "us-east",
    ip_address: str | None = None,
) -> tuple[Organization, OrganizationMembership]:
    existing = await session.execute(select(Organization).where(Organization.slug == slug))
    if existing.scalar_one_or_none() is not None:
        raise ConflictError(f"Organization slug '{slug}' is already taken.")

    org = Organization(
        name=name.strip(),
        slug=slug.strip().lower(),
        plan=plan,
        region=region,
        status="active",
    )
    session.add(org)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise ConflictError(f"Organization slug '{slug}' already exists.") from exc

    await set_organization_rls_context(session, org.id)
    seeded_roles = await seed_organization_roles(session, org.id)
    owner_role = seeded_roles["owner"]

    membership = OrganizationMembership(
        organization_id=org.id,
        user_id=creator.id,
        role_id=owner_role.id,
        status="active",
    )
    session.add(membership)
    await session.flush()

    await record_audit_event(
        session,
        organization_id=org.id,
        actor_user_id=creator.id,
        action="organization.created",
        resource_type="organization",
        resource_id=org.id,
        ip_address=ip_address,
        metadata={"slug": org.slug, "plan": org.plan},
    )
    return org, membership


async def list_organizations_for_user(
    session: AsyncSession,
    user_id: str,
) -> list[tuple[Organization, Role]]:
    stmt = (
        select(Organization, Role)
        .join(OrganizationMembership, OrganizationMembership.organization_id == Organization.id)
        .join(Role, Role.id == OrganizationMembership.role_id)
        .where(
            OrganizationMembership.user_id == user_id,
            OrganizationMembership.status == "active",
            Organization.status == "active",
        )
        .order_by(Organization.created_at.asc())
    )
    return [(org, role) for org, role in (await session.execute(stmt)).all()]


async def get_organization_by_id(session: AsyncSession, organization_id: str) -> Organization:
    org = (
        await session.execute(select(Organization).where(Organization.id == organization_id))
    ).scalar_one_or_none()
    if org is None:
        raise NotFoundError("Organization not found.")
    return org


async def update_organization(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    name: str | None = None,
    plan: str | None = None,
    region: str | None = None,
    ip_address: str | None = None,
) -> Organization:
    org = await get_organization_by_id(session, organization_id)
    changes: dict[str, object] = {}
    if name is not None:
        org.name = name.strip()
        changes["name"] = org.name
    if plan is not None:
        org.plan = plan
        changes["plan"] = plan
    if region is not None:
        org.region = region
        changes["region"] = region
    await session.flush()

    await record_audit_event(
        session,
        organization_id=org.id,
        actor_user_id=actor_user_id,
        action="organization.updated",
        resource_type="organization",
        resource_id=org.id,
        ip_address=ip_address,
        metadata=changes,
    )
    return org
