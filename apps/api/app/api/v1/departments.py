from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.security import OrganizationContext, require_permission
from app.domain.models import Department
from app.schemas.domain import (
    DepartmentCreateRequest,
    DepartmentResponse,
    DepartmentUpdateRequest,
)
from app.services.department_service import (
    create_department,
    delete_department,
    list_departments,
    update_department,
)

router = APIRouter(prefix="/departments", tags=["departments"])


def _to_dept_response(d: Department) -> DepartmentResponse:
    return DepartmentResponse(
        id=d.id,
        organization_id=d.organization_id,
        code=d.code,
        name=d.name,
        description=d.description,
        parent_department_id=d.parent_department_id,
        created_at=d.created_at,
    )


@router.get("", response_model=list[DepartmentResponse])
async def get_departments(
    context: Annotated[OrganizationContext, Depends(require_permission("departments:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[DepartmentResponse]:
    rows = await list_departments(session, context.organization_id)
    return [_to_dept_response(d) for d in rows]


@router.post("", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
async def post_department(
    payload: DepartmentCreateRequest,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("departments:manage"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> DepartmentResponse:
    ip = request.client.host if request.client else None
    dept = await create_department(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        code=payload.code,
        name=payload.name,
        description=payload.description,
        parent_department_id=payload.parent_department_id,
        ip_address=ip,
    )
    await session.commit()
    return _to_dept_response(dept)


@router.patch("/{department_id}", response_model=DepartmentResponse)
async def patch_department(
    department_id: str,
    payload: DepartmentUpdateRequest,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("departments:manage"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> DepartmentResponse:
    ip = request.client.host if request.client else None
    dept = await update_department(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        department_id=department_id,
        name=payload.name,
        description=payload.description,
        parent_department_id=payload.parent_department_id,
        ip_address=ip,
    )
    await session.commit()
    return _to_dept_response(dept)


@router.delete("/{department_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_department(
    department_id: str,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("departments:manage"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    ip = request.client.host if request.client else None
    await delete_department(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        department_id=department_id,
        ip_address=ip,
    )
    await session.commit()
