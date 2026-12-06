from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.security import OrganizationContext, require_permission
from app.schemas.domain import AuditLogResponse
from app.services.audit_service import list_audit_events

router = APIRouter(prefix="/audit-logs", tags=["audit"])


@router.get("", response_model=list[AuditLogResponse])
async def get_audit_logs(
    context: Annotated[OrganizationContext, Depends(require_permission("audit:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[AuditLogResponse]:
    rows = await list_audit_events(
        session,
        context.organization_id,
        limit=limit,
        offset=offset,
    )
    return [
        AuditLogResponse(
            id=row.id,
            organization_id=row.organization_id,
            actor_user_id=row.actor_user_id,
            action=row.action,
            resource_type=row.resource_type,
            resource_id=row.resource_id,
            request_id=row.request_id,
            ip_address=row.ip_address,
            metadata_json=row.metadata_json,
            created_at=row.created_at,
        )
        for row in rows
    ]
