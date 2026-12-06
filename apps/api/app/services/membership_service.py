from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import (
    AuthorizationError,
    ConflictError,
    DomainValidationError,
    NotFoundError,
)
from app.domain.models import OrganizationMembership, Role, User
from app.services.audit_service import record_audit_event
from app.services.department_service import get_department_in_org
from app.services.role_service import get_role_in_org


async def list_memberships(
    session: AsyncSession,
    organization_id: str,
) -> list[OrganizationMembership]:
    stmt = (
        select(OrganizationMembership)
        .options(
            selectinload(OrganizationMembership.user),
            selectinload(OrganizationMembership.role),
            selectinload(OrganizationMembership.department),
        )
        .where(OrganizationMembership.organization_id == organization_id)
        .order_by(OrganizationMembership.created_at.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def get_membership_in_org(
    session: AsyncSession,
    *,
    organization_id: str,
    membership_id: str,
) -> OrganizationMembership:
    stmt = (
        select(OrganizationMembership)
        .options(
            selectinload(OrganizationMembership.user),
            selectinload(OrganizationMembership.role),
            selectinload(OrganizationMembership.department),
        )
        .where(
            OrganizationMembership.id == membership_id,
            OrganizationMembership.organization_id == organization_id,
        )
    )
    membership = (await session.execute(stmt)).scalar_one_or_none()
    if membership is None:
        raise NotFoundError("Membership not found in active organization.")
    return membership


async def _count_active_owners(session: AsyncSession, organization_id: str) -> int:
    stmt = (
        select(func.count(OrganizationMembership.id))
        .join(Role, Role.id == OrganizationMembership.role_id)
        .where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.status == "active",
            Role.slug == "owner",
        )
    )
    return int((await session.execute(stmt)).scalar_one())


async def add_organization_member(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    actor_role_slug: str,
    user_email: str,
    role_id: str,
    department_id: str | None = None,
    ip_address: str | None = None,
) -> OrganizationMembership:
    target_user = (
        await session.execute(select(User).where(User.email == user_email.strip().lower()))
    ).scalar_one_or_none()
    if target_user is None or not target_user.is_active:
        raise NotFoundError("Target active user account not found.")

    role = await get_role_in_org(session, organization_id=organization_id, role_id=role_id)
    if role.slug == "owner" and actor_role_slug != "owner":
        raise AuthorizationError("Only an Owner can assign the Owner role.")

    if department_id is not None:
        await get_department_in_org(
            session,
            organization_id=organization_id,
            department_id=department_id,
        )

    membership = OrganizationMembership(
        organization_id=organization_id,
        user_id=target_user.id,
        role_id=role.id,
        department_id=department_id,
        status="active",
    )
    session.add(membership)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise ConflictError("User is already a member of this organization.") from exc

    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="membership.created",
        resource_type="organization_membership",
        resource_id=membership.id,
        ip_address=ip_address,
        metadata={
            "target_user_id": target_user.id,
            "role_slug": role.slug,
            "department_id": department_id,
        },
    )
    return await get_membership_in_org(
        session,
        organization_id=organization_id,
        membership_id=membership.id,
    )


async def update_organization_member(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    actor_role_slug: str,
    membership_id: str,
    role_id: str | None = None,
    department_id: str | None = None,
    clear_department: bool = False,
    status: str | None = None,
    ip_address: str | None = None,
) -> OrganizationMembership:
    membership = await get_membership_in_org(
        session,
        organization_id=organization_id,
        membership_id=membership_id,
    )

    was_active_owner = membership.role.slug == "owner" and membership.status == "active"

    if role_id is not None:
        new_role = await get_role_in_org(session, organization_id=organization_id, role_id=role_id)
        if new_role.slug == "owner" and actor_role_slug != "owner":
            raise AuthorizationError("Only an Owner can assign the Owner role.")
        if was_active_owner and new_role.slug != "owner":
            if await _count_active_owners(session, organization_id) <= 1:
                raise DomainValidationError("Cannot demote the last active organization Owner.")
        membership.role_id = new_role.id

    if clear_department:
        membership.department_id = None
    elif department_id is not None:
        await get_department_in_org(
            session,
            organization_id=organization_id,
            department_id=department_id,
        )
        membership.department_id = department_id

    if status is not None:
        if was_active_owner and status != "active":
            if await _count_active_owners(session, organization_id) <= 1:
                raise DomainValidationError("Cannot suspend the last active organization Owner.")
        membership.status = status

    await session.flush()

    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="membership.updated",
        resource_type="organization_membership",
        resource_id=membership.id,
        ip_address=ip_address,
        metadata={
            "role_id": membership.role_id,
            "department_id": membership.department_id,
            "status": membership.status,
        },
    )
    return await get_membership_in_org(
        session,
        organization_id=organization_id,
        membership_id=membership.id,
    )


async def remove_organization_member(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    membership_id: str,
    ip_address: str | None = None,
) -> None:
    membership = await get_membership_in_org(
        session,
        organization_id=organization_id,
        membership_id=membership_id,
    )
    if membership.role.slug == "owner" and membership.status == "active":
        if await _count_active_owners(session, organization_id) <= 1:
            raise DomainValidationError("Cannot remove the last active organization Owner.")

    target_user_id = membership.user_id
    await session.delete(membership)
    await session.flush()

    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="membership.deleted",
        resource_type="organization_membership",
        resource_id=membership_id,
        ip_address=ip_address,
        metadata={"target_user_id": target_user_id},
    )
