from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.security import (
    AuthenticatedClaims,
    OrganizationContext,
    get_current_active_user,
    get_verified_claims,
    require_permission,
)
from app.domain.models import User
from app.schemas.domain import UserProfileUpdateRequest, UserResponse, UserSyncRequest
from app.services.user_service import (
    list_organization_users,
    sync_user_from_claims,
    update_user_profile,
)

router = APIRouter(prefix="/users", tags=["users"])


def _to_user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        supabase_user_id=user.supabase_user_id,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.post("/sync", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def sync_authenticated_user(
    payload: UserSyncRequest,
    claims: Annotated[AuthenticatedClaims, Depends(get_verified_claims)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserResponse:
    user = await sync_user_from_claims(session, claims, full_name_override=payload.full_name)
    await session.commit()
    return _to_user_response(user)


@router.get("/me", response_model=UserResponse)
async def get_my_profile(
    user: Annotated[User, Depends(get_current_active_user)],
) -> UserResponse:
    return _to_user_response(user)


@router.patch("/me", response_model=UserResponse)
async def update_my_profile(
    payload: UserProfileUpdateRequest,
    user: Annotated[User, Depends(get_current_active_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserResponse:
    updated = await update_user_profile(session, user, full_name=payload.full_name)
    await session.commit()
    return _to_user_response(updated)


@router.get("", response_model=list[UserResponse])
async def list_org_users(
    context: Annotated[OrganizationContext, Depends(require_permission("users:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[UserResponse]:
    users = await list_organization_users(session, context.organization_id)
    return [_to_user_response(u) for u in users]
