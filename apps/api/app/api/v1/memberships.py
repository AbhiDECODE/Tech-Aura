from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.security import OrganizationContext, require_permission
from app.domain.models import OrganizationMembership
from app.schemas.domain import (
    MembershipCreateRequest,
    MembershipResponse,
    MembershipUpdateRequest,
)
from app.services.membership_service import (
    add_organization_member,
    list_memberships,
    remove_organization_member,
    update_organization_member,
)

router = APIRouter(prefix="/memberships", tags=["memberships"])


def _to_membership_response(m: OrganizationMembership) -> MembershipResponse:
    return MembershipResponse(
        id=m.id,
        organization_id=m.organization_id,
        user_id=m.user_id,
        user_email=m.user.email,
        user_full_name=m.user.full_name,
        role_id=m.role_id,
        role_slug=m.role.slug,
        role_name=m.role.name,
        department_id=m.department_id,
        department_name=m.department.name if m.department else None,
        status=m.status,
    )


@router.get("", response_model=list[MembershipResponse])
async def get_memberships(
    context: Annotated[OrganizationContext, Depends(require_permission("memberships:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[MembershipResponse]:
    rows = await list_memberships(session, context.organization_id)
    return [_to_membership_response(m) for m in rows]


@router.post("", response_model=MembershipResponse, status_code=status.HTTP_201_CREATED)
async def create_membership(
    payload: MembershipCreateRequest,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("memberships:manage"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MembershipResponse:
    ip = request.client.host if request.client else None
    membership = await add_organization_member(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        actor_role_slug=context.role_slug,
        user_email=str(payload.user_email),
        role_id=payload.role_id,
        department_id=payload.department_id,
        ip_address=ip,
    )
    await session.commit()
    return _to_membership_response(membership)


@router.patch("/{membership_id}", response_model=MembershipResponse)
async def patch_membership(
    membership_id: str,
    payload: MembershipUpdateRequest,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("memberships:manage"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MembershipResponse:
    ip = request.client.host if request.client else None
    membership = await update_organization_member(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        actor_role_slug=context.role_slug,
        membership_id=membership_id,
        role_id=payload.role_id,
        department_id=payload.department_id,
        clear_department=payload.clear_department,
        status=payload.status,
        ip_address=ip,
    )
    await session.commit()
    return _to_membership_response(membership)


@router.delete("/{membership_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_membership(
    membership_id: str,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("memberships:manage"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    ip = request.client.host if request.client else None
    await remove_organization_member(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        membership_id=membership_id,
        ip_address=ip,
    )
    await session.commit()
