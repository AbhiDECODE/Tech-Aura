from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.security import OrganizationContext, require_permission
from app.domain.models import AgentRun
from app.schemas.domain import AgentRunResponse, JobEnqueueRequest
from app.services.job_service import (
    enqueue_agent_run_job,
    get_agent_run_in_org,
    list_agent_runs,
)

router = APIRouter(prefix="/jobs", tags=["jobs"])


def _to_run_response(run: AgentRun) -> AgentRunResponse:
    return AgentRunResponse(
        id=run.id,
        organization_id=run.organization_id,
        requested_by_user_id=run.requested_by_user_id,
        provider=run.provider,
        model=run.model,
        status=run.status,
        job_id=run.job_id,
        prompt_summary=run.prompt_summary,
        result_summary=run.result_summary,
        created_at=run.created_at,
    )


@router.get("/agent-runs", response_model=list[AgentRunResponse])
async def get_agent_runs(
    context: Annotated[OrganizationContext, Depends(require_permission("jobs:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[AgentRunResponse]:
    rows = await list_agent_runs(session, context.organization_id)
    return [_to_run_response(r) for r in rows]


@router.get("/agent-runs/{run_id}", response_model=AgentRunResponse)
async def get_agent_run(
    run_id: str,
    context: Annotated[OrganizationContext, Depends(require_permission("jobs:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AgentRunResponse:
    run = await get_agent_run_in_org(
        session,
        organization_id=context.organization_id,
        run_id=run_id,
    )
    return _to_run_response(run)


@router.post("/agent-runs", response_model=AgentRunResponse, status_code=status.HTTP_202_ACCEPTED)
async def enqueue_agent_run(
    payload: JobEnqueueRequest,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("jobs:enqueue"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AgentRunResponse:
    ip = request.client.host if request.client else None
    run = await enqueue_agent_run_job(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        prompt=payload.prompt,
        provider=payload.provider,
        model=payload.model or "default",
        ip_address=ip,
    )
    await session.commit()
    return _to_run_response(run)
