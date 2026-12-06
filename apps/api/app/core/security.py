from __future__ import annotations

from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from typing import Annotated, Any

import jwt
from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.database import get_db_session, set_organization_rls_context
from app.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ServiceUnavailableError,
)
from app.core.logging import organization_id_ctx, user_id_ctx
from app.domain.models import Organization, OrganizationMembership, Role, RolePermission, User

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True, slots=True)
class AuthenticatedClaims:
    supabase_user_id: str
    email: str
    full_name: str


@dataclass(frozen=True, slots=True)
class OrganizationContext:
    user_id: str
    supabase_user_id: str
    email: str
    organization_id: str
    organization_slug: str
    membership_id: str
    role_id: str
    role_slug: str
    department_id: str | None
    permissions: frozenset[str]


def decode_supabase_jwt(token: str, settings: Settings) -> AuthenticatedClaims:
    if not settings.supabase_jwt_secret:
        raise ServiceUnavailableError(
            "Authentication secret is not configured.",
            code="auth_not_configured",
        )
    try:
        payload = jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            audience=settings.supabase_jwt_audience,
            options={"require": ["sub", "exp"]},
        )
    except InvalidTokenError as exc:
        raise AuthenticationError(
            "Invalid or expired authentication token.",
            code="invalid_token",
        ) from exc

    subject = payload.get("sub")
    email = payload.get("email")
    if not isinstance(subject, str) or not subject.strip():
        raise AuthenticationError("Token missing subject claim.", code="invalid_token_claims")
    if not isinstance(email, str) or "@" not in email:
        raise AuthenticationError("Token missing valid email claim.", code="invalid_token_claims")

    user_meta = payload.get("user_metadata")
    full_name = ""
    if isinstance(user_meta, dict) and isinstance(user_meta.get("full_name"), str):
        full_name = user_meta["full_name"]

    return AuthenticatedClaims(
        supabase_user_id=subject.strip(),
        email=email.strip().lower(),
        full_name=full_name.strip(),
    )


async def get_verified_claims(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthenticatedClaims:
    if credentials is None or not credentials.credentials:
        raise AuthenticationError("Missing bearer token.", code="missing_token")
    claims = decode_supabase_jwt(credentials.credentials, settings)
    user_id_ctx.set(claims.supabase_user_id)
    return claims


async def get_current_active_user(
    claims: Annotated[AuthenticatedClaims, Depends(get_verified_claims)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> User:
    result = await session.execute(
        select(User).where(User.supabase_user_id == claims.supabase_user_id)
    )
    user = result.scalar_one_or_none()
    if user is None:
        raise AuthenticationError(
            "User profile is not provisioned. Sync user account first.",
            code="user_not_provisioned",
        )
    if not user.is_active:
        raise AuthorizationError("User account is deactivated.", code="user_inactive")
    user_id_ctx.set(user.id)
    return user


async def get_organization_context(
    user: Annotated[User, Depends(get_current_active_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    x_organization_id: Annotated[str | None, Header(alias="X-Organization-Id")] = None,
) -> OrganizationContext:
    """
    Resolve organization context strictly from server-side OrganizationMembership rows.
    Client-supplied X-Organization-Id is only used as a selector and rejected with 403
    unless an active membership exists for (user.id, x_organization_id).
    """
    stmt = (
        select(OrganizationMembership, Organization, Role)
        .join(Organization, Organization.id == OrganizationMembership.organization_id)
        .join(Role, Role.id == OrganizationMembership.role_id)
        .where(
            OrganizationMembership.user_id == user.id,
            OrganizationMembership.status == "active",
            Organization.status == "active",
        )
        .order_by(OrganizationMembership.created_at.asc())
    )

    if x_organization_id is not None:
        clean_org_id = x_organization_id.strip()
        if not clean_org_id:
            raise AuthorizationError("Invalid X-Organization-Id header.", code="invalid_org_header")
        stmt = stmt.where(OrganizationMembership.organization_id == clean_org_id)

    row = (await session.execute(stmt)).first()
    if row is None:
        raise AuthorizationError(
            "No active membership found for the requested organization.",
            code="organization_access_denied",
        )

    membership, org, role = row
    await set_organization_rls_context(session, org.id)
    organization_id_ctx.set(org.id)

    perm_rows = (
        await session.execute(
            select(RolePermission.permission_code).where(
                RolePermission.organization_id == org.id,
                RolePermission.role_id == role.id,
            )
        )
    ).scalars()

    return OrganizationContext(
        user_id=user.id,
        supabase_user_id=user.supabase_user_id,
        email=user.email,
        organization_id=org.id,
        organization_slug=org.slug,
        membership_id=membership.id,
        role_id=role.id,
        role_slug=role.slug,
        department_id=membership.department_id,
        permissions=frozenset(perm_rows),
    )


def require_permission(
    permission_code: str,
) -> Callable[..., Coroutine[Any, Any, OrganizationContext]]:
    async def dependency(
        context: Annotated[OrganizationContext, Depends(get_organization_context)],
    ) -> OrganizationContext:
        if permission_code not in context.permissions:
            raise AuthorizationError(
                f"Insufficient permissions: '{permission_code}' is required.",
                code="insufficient_permissions",
                details={"required_permission": permission_code, "role": context.role_slug},
            )
        return context

    return dependency
