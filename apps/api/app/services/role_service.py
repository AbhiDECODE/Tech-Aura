from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import (
    AuthorizationError,
    ConflictError,
    DomainValidationError,
    NotFoundError,
)
from app.core.rbac import ALL_PERMISSION_CODES
from app.domain.models import Permission, Role, RolePermission
from app.services.audit_service import record_audit_event


async def list_permission_catalog(session: AsyncSession) -> list[Permission]:
    stmt = select(Permission).order_by(Permission.module.asc(), Permission.code.asc())
    return list((await session.execute(stmt)).scalars().all())


async def list_organization_roles(session: AsyncSession, organization_id: str) -> list[Role]:
    stmt = (
        select(Role)
        .options(selectinload(Role.permissions))
        .where(Role.organization_id == organization_id)
        .order_by(Role.slug.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def get_role_in_org(
    session: AsyncSession,
    *,
    organization_id: str,
    role_id: str,
) -> Role:
    stmt = (
        select(Role)
        .options(selectinload(Role.permissions))
        .where(Role.id == role_id, Role.organization_id == organization_id)
    )
    role = (await session.execute(stmt)).scalar_one_or_none()
    if role is None:
        raise NotFoundError("Role not found in active organization.")
    return role


def _validate_permission_codes(
    permission_codes: list[str],
    actor_permissions: frozenset[str],
    actor_role_slug: str,
) -> list[str]:
    unique_codes = sorted(set(permission_codes))
    unknown = [c for c in unique_codes if c not in ALL_PERMISSION_CODES]
    if unknown:
        raise DomainValidationError(
            "Unknown permission codes supplied.",
            details={"unknown_permissions": unknown},
        )
    if actor_role_slug != "owner":
        disallowed = [c for c in unique_codes if c not in actor_permissions]
        if disallowed:
            raise AuthorizationError(
                "Cannot grant permissions you do not hold.",
                code="privilege_escalation_denied",
                details={"disallowed_permissions": disallowed},
            )
    return unique_codes


async def create_custom_role(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    actor_role_slug: str,
    actor_permissions: frozenset[str],
    slug: str,
    name: str,
    description: str,
    permission_codes: list[str],
    ip_address: str | None = None,
) -> Role:
    validated_codes = _validate_permission_codes(
        permission_codes,
        actor_permissions,
        actor_role_slug,
    )
    role = Role(
        organization_id=organization_id,
        slug=slug.strip().lower(),
        name=name.strip(),
        description=description.strip(),
        is_system=False,
    )
    session.add(role)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise ConflictError(f"Role slug '{role.slug}' already exists in organization.") from exc

    for code in validated_codes:
        session.add(
            RolePermission(
                organization_id=organization_id,
                role_id=role.id,
                permission_code=code,
            )
        )
    await session.flush()

    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="role.created",
        resource_type="role",
        resource_id=role.id,
        ip_address=ip_address,
        metadata={"slug": role.slug, "permissions": validated_codes},
    )
    return await get_role_in_org(session, organization_id=organization_id, role_id=role.id)


async def replace_role_permissions(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    actor_role_slug: str,
    actor_permissions: frozenset[str],
    role_id: str,
    permission_codes: list[str],
    ip_address: str | None = None,
) -> Role:
    role = await get_role_in_org(session, organization_id=organization_id, role_id=role_id)
    if role.slug == "owner":
        raise AuthorizationError(
            "Owner system role permissions cannot be modified.",
            code="protected_system_role",
        )

    validated_codes = _validate_permission_codes(
        permission_codes,
        actor_permissions,
        actor_role_slug,
    )
    role.permissions.clear()
    await session.flush()

    for code in validated_codes:
        role.permissions.append(
            RolePermission(
                organization_id=organization_id,
                role_id=role.id,
                permission_code=code,
            )
        )
    await session.flush()

    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="role.permissions_updated",
        resource_type="role",
        resource_id=role.id,
        ip_address=ip_address,
        metadata={"slug": role.slug, "permissions": validated_codes},
    )
    return await get_role_in_org(session, organization_id=organization_id, role_id=role.id)
