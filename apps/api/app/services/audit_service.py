from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import request_id_ctx
from app.domain.models import AuditLog


async def record_audit_event(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    ip_address: str | None = None,
    metadata: dict[str, object] | None = None,
) -> AuditLog:
    entry = AuditLog(
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        request_id=request_id_ctx.get(),
        ip_address=ip_address,
        metadata_json=metadata or {},
    )
    session.add(entry)
    await session.flush()
    return entry


async def list_audit_events(
    session: AsyncSession,
    organization_id: str,
    *,
    limit: int = 50,
    offset: int = 0,
) -> list[AuditLog]:
    stmt = (
        select(AuditLog)
        .where(AuditLog.organization_id == organization_id)
        .order_by(desc(AuditLog.created_at))
        .limit(limit)
        .offset(offset)
    )
    return list((await session.execute(stmt)).scalars().all())
