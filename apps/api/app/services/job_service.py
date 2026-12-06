from __future__ import annotations

from uuid import uuid4

from arq import create_pool
from arq.connections import RedisSettings
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import NotFoundError, ServiceUnavailableError
from app.domain.models import AgentRun
from app.services.audit_service import record_audit_event


async def enqueue_agent_run_job(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    prompt: str,
    provider: str,
    model: str,
    ip_address: str | None = None,
) -> AgentRun:
    settings = get_settings()
    job_id = f"job_{uuid4().hex}"

    run = AgentRun(
        organization_id=organization_id,
        requested_by_user_id=actor_user_id,
        provider=provider,
        model=model,
        status="queued",
        job_id=job_id,
        prompt_summary=prompt[:500],
    )
    session.add(run)
    await session.flush()

    try:
        pool = await create_pool(RedisSettings.from_dsn(settings.redis_url))
        try:
            await pool.enqueue_job(
                "execute_agent_job",
                organization_id,
                prompt,
                provider,
                _job_id=job_id,
            )
        finally:
            await pool.aclose()
    except Exception as exc:
        raise ServiceUnavailableError(
            "Background job queue unavailable.",
            code="queue_unavailable",
        ) from exc

    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="job.enqueued",
        resource_type="agent_run",
        resource_id=run.id,
        ip_address=ip_address,
        metadata={"job_id": job_id, "provider": provider},
    )
    return run


async def list_agent_runs(session: AsyncSession, organization_id: str) -> list[AgentRun]:
    stmt = (
        select(AgentRun)
        .where(AgentRun.organization_id == organization_id)
        .order_by(desc(AgentRun.created_at))
        .limit(50)
    )
    return list((await session.execute(stmt)).scalars().all())


async def get_agent_run_in_org(
    session: AsyncSession,
    *,
    organization_id: str,
    run_id: str,
) -> AgentRun:
    run = (
        await session.execute(
            select(AgentRun).where(
                AgentRun.id == run_id,
                AgentRun.organization_id == organization_id,
            )
        )
    ).scalar_one_or_none()
    if run is None:
        raise NotFoundError("Background job run not found in active organization.")
    return run
