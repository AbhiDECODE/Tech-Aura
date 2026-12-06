from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import AuthenticatedClaims
from app.domain.models import OrganizationMembership, User


async def sync_user_from_claims(
    session: AsyncSession,
    claims: AuthenticatedClaims,
    *,
    full_name_override: str | None = None,
) -> User:
    result = await session.execute(
        select(User).where(User.supabase_user_id == claims.supabase_user_id)
    )
    user = result.scalar_one_or_none()
    resolved_name = (
        full_name_override.strip()
        if full_name_override and full_name_override.strip()
        else claims.full_name
    )

    if user is None:
        user = User(
            supabase_user_id=claims.supabase_user_id,
            email=claims.email,
            full_name=resolved_name,
            is_active=True,
        )
        session.add(user)
        await session.flush()
        return user

    user.email = claims.email
    if resolved_name:
        user.full_name = resolved_name
    await session.flush()
    return user


async def update_user_profile(
    session: AsyncSession,
    user: User,
    *,
    full_name: str,
) -> User:
    user.full_name = full_name.strip()
    await session.flush()
    return user


async def list_organization_users(
    session: AsyncSession,
    organization_id: str,
) -> list[User]:
    stmt = (
        select(User)
        .join(OrganizationMembership, OrganizationMembership.user_id == User.id)
        .where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.status == "active",
        )
        .order_by(User.email.asc())
    )
    return list((await session.execute(stmt)).scalars().all())
