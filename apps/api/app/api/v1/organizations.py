from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.security import (
    AuthenticatedClaims,
    OrganizationContext,
    get_current_active_user,
    get_organization_context,
    get_verified_claims,
    require_permission,
)
from app.domain.models import User
from app.schemas.domain import (
    OrganizationContextResponse,
    OrganizationCreateRequest,
    OrganizationResponse,
    OrganizationSummaryItem,
    OrganizationUpdateRequest,
)
from app.services.organization_service import (
    create_organization_with_owner,
    get_organization_by_id,
    list_organizations_for_user,
    update_organization,
)
from app.services.user_service import sync_user_from_claims

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.get("/context", response_model=OrganizationContextResponse)
async def read_active_organization_context(
    context: Annotated[OrganizationContext, Depends(get_organization_context)],
) -> OrganizationContextResponse:
    return OrganizationContextResponse(
        organization_id=context.organization_id,
        organization_slug=context.organization_slug,
        user_id=context.user_id,
        email=context.email,
        role_id=context.role_id,
        role_slug=context.role_slug,
        department_id=context.department_id,
        permissions=sorted(context.permissions),
    )


@router.get("", response_model=list[OrganizationSummaryItem])
async def list_my_organizations(
    user: Annotated[User, Depends(get_current_active_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[OrganizationSummaryItem]:
    rows = await list_organizations_for_user(session, user.id)
    return [
        OrganizationSummaryItem(
            organization=OrganizationResponse(
                id=org.id,
                slug=org.slug,
                name=org.name,
                plan=org.plan,
                region=org.region,
                status=org.status,
                created_at=org.created_at,
            ),
            role_slug=role.slug,
            role_name=role.name,
        )
        for org, role in rows
    ]


@router.post("", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
async def create_organization(
    payload: OrganizationCreateRequest,
    request: Request,
    claims: Annotated[AuthenticatedClaims, Depends(get_verified_claims)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> OrganizationResponse:
    user = await sync_user_from_claims(session, claims)
    ip = request.client.host if request.client else None
    org, _membership = await create_organization_with_owner(
        session,
        creator=user,
        name=payload.name,
        slug=payload.slug,
        plan=payload.plan,
        region=payload.region,
        ip_address=ip,
    )
    await session.commit()
    return OrganizationResponse(
        id=org.id,
        slug=org.slug,
        name=org.name,
        plan=org.plan,
        region=org.region,
        status=org.status,
        created_at=org.created_at,
    )


@router.get("/current", response_model=OrganizationResponse)
async def get_current_organization(
    context: Annotated[OrganizationContext, Depends(require_permission("organization:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> OrganizationResponse:
    org = await get_organization_by_id(session, context.organization_id)
    return OrganizationResponse(
        id=org.id,
        slug=org.slug,
        name=org.name,
        plan=org.plan,
        region=org.region,
        status=org.status,
        created_at=org.created_at,
    )


@router.patch("/current", response_model=OrganizationResponse)
async def patch_current_organization(
    payload: OrganizationUpdateRequest,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("organization:manage"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> OrganizationResponse:
    ip = request.client.host if request.client else None
    org = await update_organization(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        name=payload.name,
        plan=payload.plan,
        region=payload.region,
        ip_address=ip,
    )
    await session.commit()
    return OrganizationResponse(
        id=org.id,
        slug=org.slug,
        name=org.name,
        plan=org.plan,
        region=org.region,
        status=org.status,
        created_at=org.created_at,
    )
