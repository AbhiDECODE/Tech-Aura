from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.security import OrganizationContext, require_permission
from app.domain.models import Role
from app.schemas.domain import (
    PermissionResponse,
    RoleCreateRequest,
    RolePermissionsUpdateRequest,
    RoleResponse,
)
from app.services.role_service import (
    create_custom_role,
    list_organization_roles,
    list_permission_catalog,
    replace_role_permissions,
)

router = APIRouter(tags=["roles & permissions"])


def _to_role_response(role: Role) -> RoleResponse:
    return RoleResponse(
        id=role.id,
        organization_id=role.organization_id,
        slug=role.slug,
        name=role.name,
        description=role.description,
        is_system=role.is_system,
        permissions=sorted(rp.permission_code for rp in role.permissions),
    )


@router.get("/permissions", response_model=list[PermissionResponse])
async def get_permissions(
    _context: Annotated[OrganizationContext, Depends(require_permission("roles:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[PermissionResponse]:
    rows = await list_permission_catalog(session)
    return [
        PermissionResponse(code=p.code, module=p.module, description=p.description) for p in rows
    ]


@router.get("/roles", response_model=list[RoleResponse])
async def get_roles(
    context: Annotated[OrganizationContext, Depends(require_permission("roles:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[RoleResponse]:
    roles = await list_organization_roles(session, context.organization_id)
    return [_to_role_response(r) for r in roles]


@router.post("/roles", response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
async def create_role(
    payload: RoleCreateRequest,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("roles:manage"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> RoleResponse:
    ip = request.client.host if request.client else None
    role = await create_custom_role(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        actor_role_slug=context.role_slug,
        actor_permissions=context.permissions,
        slug=payload.slug,
        name=payload.name,
        description=payload.description,
        permission_codes=payload.permission_codes,
        ip_address=ip,
    )
    await session.commit()
    return _to_role_response(role)


@router.put("/roles/{role_id}/permissions", response_model=RoleResponse)
async def update_role_permissions(
    role_id: str,
    payload: RolePermissionsUpdateRequest,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("roles:manage"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> RoleResponse:
    ip = request.client.host if request.client else None
    role = await replace_role_permissions(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        actor_role_slug=context.role_slug,
        actor_permissions=context.permissions,
        role_id=role_id,
        permission_codes=payload.permission_codes,
        ip_address=ip,
    )
    await session.commit()
    return _to_role_response(role)
