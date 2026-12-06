from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.security import OrganizationContext, require_permission
from app.modules.operations import service
from app.modules.operations.schemas import (
    ApprovalCreate,
    ApprovalDecisionRequest,
    ApprovalOut,
    MilestoneCreate,
    MilestoneOut,
    ProjectCreate,
    ProjectOut,
    TaskCreate,
    TaskOut,
    TaskStatusUpdate,
    TeamAssignmentCreate,
    TeamAssignmentOut,
    WorkloadEntryOut,
)

router = APIRouter(prefix="/operations", tags=["operations"])


@router.get("/projects", response_model=list[ProjectOut])
async def get_projects(
    context: Annotated[OrganizationContext, Depends(require_permission("operations:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[ProjectOut]:
    return await service.list_projects_with_progress(session, context.organization_id)


@router.post("/projects", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
async def post_project(
    payload: ProjectCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("operations:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ProjectOut:
    p = await service.create_project(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return ProjectOut(
        id=p.id,
        organization_id=p.organization_id,
        department_id=p.department_id,
        name=p.name,
        description=p.description,
        due_date=p.due_date,
        status=p.status,
        progress_percent=0,
    )


@router.get("/milestones", response_model=list[MilestoneOut])
async def get_milestones(
    context: Annotated[OrganizationContext, Depends(require_permission("operations:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[MilestoneOut]:
    rows = await service.list_milestones(session, context.organization_id)
    return [
        MilestoneOut(
            id=r.id,
            organization_id=r.organization_id,
            project_id=r.project_id,
            title=r.title,
            due_date=r.due_date,
            status=r.status,
        )
        for r in rows
    ]


@router.post("/milestones", response_model=MilestoneOut, status_code=status.HTTP_201_CREATED)
async def post_milestone(
    payload: MilestoneCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("operations:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MilestoneOut:
    r = await service.create_milestone(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return MilestoneOut(
        id=r.id,
        organization_id=r.organization_id,
        project_id=r.project_id,
        title=r.title,
        due_date=r.due_date,
        status=r.status,
    )


@router.get("/tasks", response_model=list[TaskOut])
async def get_tasks(
    context: Annotated[OrganizationContext, Depends(require_permission("operations:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[TaskOut]:
    rows = await service.list_tasks(session, context.organization_id)
    return [
        TaskOut(
            id=r.id,
            organization_id=r.organization_id,
            project_id=r.project_id,
            milestone_id=r.milestone_id,
            title=r.title,
            assignee_user_id=r.assignee_user_id,
            estimated_hours=float(r.estimated_hours),
            priority=r.priority,
            status=r.status,
        )
        for r in rows
    ]


@router.post("/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def post_task(
    payload: TaskCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("operations:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TaskOut:
    r = await service.create_task(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return TaskOut(
        id=r.id,
        organization_id=r.organization_id,
        project_id=r.project_id,
        milestone_id=r.milestone_id,
        title=r.title,
        assignee_user_id=r.assignee_user_id,
        estimated_hours=float(r.estimated_hours),
        priority=r.priority,
        status=r.status,
    )


@router.patch("/tasks/{task_id}/status", response_model=TaskOut)
async def patch_task_status(
    task_id: str,
    payload: TaskStatusUpdate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("operations:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TaskOut:
    r = await service.update_task_status(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        task_id=task_id,
        status_value=payload.status,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return TaskOut(
        id=r.id,
        organization_id=r.organization_id,
        project_id=r.project_id,
        milestone_id=r.milestone_id,
        title=r.title,
        assignee_user_id=r.assignee_user_id,
        estimated_hours=float(r.estimated_hours),
        priority=r.priority,
        status=r.status,
    )


@router.post("/assignments", response_model=TeamAssignmentOut, status_code=status.HTTP_201_CREATED)
async def post_assignment(
    payload: TeamAssignmentCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("operations:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TeamAssignmentOut:
    r = await service.assign_team_member(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return TeamAssignmentOut(
        id=r.id,
        organization_id=r.organization_id,
        project_id=r.project_id,
        user_id=r.user_id,
        allocation_percent=r.allocation_percent,
    )


@router.get("/workload", response_model=list[WorkloadEntryOut])
async def get_workload(
    context: Annotated[OrganizationContext, Depends(require_permission("operations:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[WorkloadEntryOut]:
    return await service.compute_workload(session, context.organization_id)


@router.get("/approvals", response_model=list[ApprovalOut])
async def get_approvals(
    context: Annotated[OrganizationContext, Depends(require_permission("operations:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[ApprovalOut]:
    rows = await service.list_approvals(session, context.organization_id)
    return [
        ApprovalOut(
            id=r.id,
            organization_id=r.organization_id,
            title=r.title,
            module=r.module,
            requested_by_user_id=r.requested_by_user_id,
            decided_by_user_id=r.decided_by_user_id,
            risk_level=r.risk_level,
            decision_note=r.decision_note,
            status=r.status,
        )
        for r in rows
    ]


@router.post("/approvals", response_model=ApprovalOut, status_code=status.HTTP_201_CREATED)
async def post_approval(
    payload: ApprovalCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("operations:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ApprovalOut:
    r = await service.create_approval(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return ApprovalOut(
        id=r.id,
        organization_id=r.organization_id,
        title=r.title,
        module=r.module,
        requested_by_user_id=r.requested_by_user_id,
        decided_by_user_id=r.decided_by_user_id,
        risk_level=r.risk_level,
        decision_note=r.decision_note,
        status=r.status,
    )


@router.patch("/approvals/{approval_id}/decision", response_model=ApprovalOut)
async def patch_approval_decision(
    approval_id: str,
    payload: ApprovalDecisionRequest,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("operations:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ApprovalOut:
    r = await service.decide_approval(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        approval_id=approval_id,
        decision=payload.status,
        note=payload.decision_note,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return ApprovalOut(
        id=r.id,
        organization_id=r.organization_id,
        title=r.title,
        module=r.module,
        requested_by_user_id=r.requested_by_user_id,
        decided_by_user_id=r.decided_by_user_id,
        risk_level=r.risk_level,
        decision_note=r.decision_note,
        status=r.status,
    )
