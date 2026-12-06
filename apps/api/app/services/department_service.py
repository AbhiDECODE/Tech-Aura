from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, DomainValidationError, NotFoundError
from app.domain.models import Department
from app.services.audit_service import record_audit_event


async def list_departments(session: AsyncSession, organization_id: str) -> list[Department]:
    stmt = (
        select(Department)
        .where(Department.organization_id == organization_id)
        .order_by(Department.name.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def get_department_in_org(
    session: AsyncSession,
    *,
    organization_id: str,
    department_id: str,
) -> Department:
    dept = (
        await session.execute(
            select(Department).where(
                Department.id == department_id,
                Department.organization_id == organization_id,
            )
        )
    ).scalar_one_or_none()
    if dept is None:
        raise NotFoundError("Department not found in active organization.")
    return dept


async def create_department(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    code: str,
    name: str,
    description: str = "",
    parent_department_id: str | None = None,
    ip_address: str | None = None,
) -> Department:
    if parent_department_id is not None:
        await get_department_in_org(
            session,
            organization_id=organization_id,
            department_id=parent_department_id,
        )

    dept = Department(
        organization_id=organization_id,
        code=code.strip().upper(),
        name=name.strip(),
        description=description.strip(),
        parent_department_id=parent_department_id,
    )
    session.add(dept)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise ConflictError(f"Department code '{dept.code}' already exists.") from exc

    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="department.created",
        resource_type="department",
        resource_id=dept.id,
        ip_address=ip_address,
        metadata={"code": dept.code, "name": dept.name},
    )
    return dept


async def update_department(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    department_id: str,
    name: str | None = None,
    description: str | None = None,
    parent_department_id: str | None = None,
    ip_address: str | None = None,
) -> Department:
    dept = await get_department_in_org(
        session,
        organization_id=organization_id,
        department_id=department_id,
    )
    if parent_department_id is not None:
        if parent_department_id == department_id:
            raise DomainValidationError("Department cannot be its own parent.")
        await get_department_in_org(
            session,
            organization_id=organization_id,
            department_id=parent_department_id,
        )
        dept.parent_department_id = parent_department_id

    if name is not None:
        dept.name = name.strip()
    if description is not None:
        dept.description = description.strip()
    await session.flush()

    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="department.updated",
        resource_type="department",
        resource_id=dept.id,
        ip_address=ip_address,
        metadata={"name": dept.name},
    )
    return dept


async def delete_department(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    department_id: str,
    ip_address: str | None = None,
) -> None:
    dept = await get_department_in_org(
        session,
        organization_id=organization_id,
        department_id=department_id,
    )
    await session.delete(dept)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="department.deleted",
        resource_type="department",
        resource_id=department_id,
        ip_address=ip_address,
        metadata={"code": dept.code},
    )
