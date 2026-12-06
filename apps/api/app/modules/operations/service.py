from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, DomainValidationError, NotFoundError
from app.core.module_helpers import get_org_record_or_404
from app.domain.models import OrganizationMembership
from app.modules.operations.models import (
    OpsApproval,
    OpsMilestone,
    OpsProject,
    OpsTask,
    OpsTeamAssignment,
)
from app.modules.operations.schemas import (
    ApprovalCreate,
    MilestoneCreate,
    ProjectCreate,
    ProjectOut,
    TaskCreate,
    TeamAssignmentCreate,
    WorkloadEntryOut,
)
from app.services.audit_service import record_audit_event
from app.services.department_service import get_department_in_org


async def _ensure_org_member_user(
    session: AsyncSession,
    *,
    organization_id: str,
    user_id: str,
) -> None:
    member = (
        await session.execute(
            select(OrganizationMembership).where(
                OrganizationMembership.organization_id == organization_id,
                OrganizationMembership.user_id == user_id,
                OrganizationMembership.status == "active",
            )
        )
    ).scalar_one_or_none()
    if member is None:
        raise NotFoundError("Assignee user is not an active member of this organization.")


async def list_projects_with_progress(
    session: AsyncSession,
    organization_id: str,
) -> list[ProjectOut]:
    projects = list(
        (
            await session.execute(
                select(OpsProject)
                .where(OpsProject.organization_id == organization_id)
                .order_by(desc(OpsProject.created_at))
            )
        )
        .scalars()
        .all()
    )
    tasks = list(
        (
            await session.execute(
                select(OpsTask).where(OpsTask.organization_id == organization_id)
            )
        )
        .scalars()
        .all()
    )
    out: list[ProjectOut] = []
    for p in projects:
        proj_tasks = [t for t in tasks if t.project_id == p.id]
        done_count = sum(1 for t in proj_tasks if t.status == "done")
        progress = round((done_count / len(proj_tasks)) * 100) if proj_tasks else 0
        out.append(
            ProjectOut(
                id=p.id,
                organization_id=p.organization_id,
                department_id=p.department_id,
                name=p.name,
                description=p.description,
                due_date=p.due_date,
                status=p.status,
                progress_percent=progress,
            )
        )
    return out


async def create_project(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: ProjectCreate,
    ip_address: str | None = None,
) -> OpsProject:
    if payload.department_id is not None:
        await get_department_in_org(
            session,
            organization_id=organization_id,
            department_id=payload.department_id,
        )
    project = OpsProject(
        organization_id=organization_id,
        department_id=payload.department_id,
        name=payload.name.strip(),
        description=payload.description.strip(),
        owner_user_id=actor_user_id,
        due_date=payload.due_date,
    )
    session.add(project)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="operations.project.created",
        resource_type="ops_project",
        resource_id=project.id,
        ip_address=ip_address,
    )
    return project


async def list_milestones(session: AsyncSession, organization_id: str) -> list[OpsMilestone]:
    stmt = (
        select(OpsMilestone)
        .where(OpsMilestone.organization_id == organization_id)
        .order_by(OpsMilestone.due_date.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_milestone(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: MilestoneCreate,
    ip_address: str | None = None,
) -> OpsMilestone:
    await get_org_record_or_404(
        session,
        OpsProject,
        organization_id=organization_id,
        record_id=payload.project_id,
        entity_name="Project",
    )
    ms = OpsMilestone(
        organization_id=organization_id,
        project_id=payload.project_id,
        title=payload.title.strip(),
        due_date=payload.due_date,
    )
    session.add(ms)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="operations.milestone.created",
        resource_type="ops_milestone",
        resource_id=ms.id,
        ip_address=ip_address,
    )
    return ms


async def list_tasks(session: AsyncSession, organization_id: str) -> list[OpsTask]:
    stmt = (
        select(OpsTask)
        .where(OpsTask.organization_id == organization_id)
        .order_by(desc(OpsTask.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_task(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: TaskCreate,
    ip_address: str | None = None,
) -> OpsTask:
    await get_org_record_or_404(
        session,
        OpsProject,
        organization_id=organization_id,
        record_id=payload.project_id,
        entity_name="Project",
    )
    if payload.milestone_id is not None:
        ms = await get_org_record_or_404(
            session,
            OpsMilestone,
            organization_id=organization_id,
            record_id=payload.milestone_id,
            entity_name="Milestone",
        )
        if ms.project_id != payload.project_id:
            raise DomainValidationError("Milestone does not belong to target project.")
    if payload.assignee_user_id is not None:
        await _ensure_org_member_user(
            session,
            organization_id=organization_id,
            user_id=payload.assignee_user_id,
        )
    task = OpsTask(
        organization_id=organization_id,
        project_id=payload.project_id,
        milestone_id=payload.milestone_id,
        title=payload.title.strip(),
        assignee_user_id=payload.assignee_user_id,
        estimated_hours=payload.estimated_hours,
        priority=payload.priority,
    )
    session.add(task)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="operations.task.created",
        resource_type="ops_task",
        resource_id=task.id,
        ip_address=ip_address,
    )
    return task


async def update_task_status(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    task_id: str,
    status_value: str,
    ip_address: str | None = None,
) -> OpsTask:
    task = await get_org_record_or_404(
        session,
        OpsTask,
        organization_id=organization_id,
        record_id=task_id,
        entity_name="Task",
    )
    task.status = status_value
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="operations.task.status_updated",
        resource_type="ops_task",
        resource_id=task.id,
        ip_address=ip_address,
        metadata={"status": status_value},
    )
    return task


async def assign_team_member(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: TeamAssignmentCreate,
    ip_address: str | None = None,
) -> OpsTeamAssignment:
    await get_org_record_or_404(
        session,
        OpsProject,
        organization_id=organization_id,
        record_id=payload.project_id,
        entity_name="Project",
    )
    await _ensure_org_member_user(
        session,
        organization_id=organization_id,
        user_id=payload.user_id,
    )
    assignment = OpsTeamAssignment(
        organization_id=organization_id,
        project_id=payload.project_id,
        user_id=payload.user_id,
        allocation_percent=payload.allocation_percent,
    )
    session.add(assignment)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise ConflictError("User is already assigned to this project.") from exc
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="operations.assignment.created",
        resource_type="ops_team_assignment",
        resource_id=assignment.id,
        ip_address=ip_address,
    )
    return assignment


async def compute_workload(session: AsyncSession, organization_id: str) -> list[WorkloadEntryOut]:
    tasks = await list_tasks(session, organization_id)
    assignments = list(
        (
            await session.execute(
                select(OpsTeamAssignment).where(
                    OpsTeamAssignment.organization_id == organization_id
                )
            )
        )
        .scalars()
        .all()
    )
    user_ids = {t.assignee_user_id for t in tasks if t.assignee_user_id} | {
        a.user_id for a in assignments
    }
    results: list[WorkloadEntryOut] = []
    for uid in sorted(user_ids):
        open_tasks = [t for t in tasks if t.assignee_user_id == uid and t.status != "done"]
        alloc = sum(a.allocation_percent for a in assignments if a.user_id == uid)
        results.append(
            WorkloadEntryOut(
                user_id=uid,
                open_tasks=len(open_tasks),
                total_estimated_hours=round(sum(float(t.estimated_hours) for t in open_tasks), 2),
                total_allocation_percent=alloc,
            )
        )
    return results


async def list_approvals(session: AsyncSession, organization_id: str) -> list[OpsApproval]:
    stmt = (
        select(OpsApproval)
        .where(OpsApproval.organization_id == organization_id)
        .order_by(desc(OpsApproval.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_approval(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: ApprovalCreate,
    ip_address: str | None = None,
) -> OpsApproval:
    apr = OpsApproval(
        organization_id=organization_id,
        title=payload.title.strip(),
        module=payload.module.strip(),
        requested_by_user_id=actor_user_id,
        risk_level=payload.risk_level,
    )
    session.add(apr)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="operations.approval.requested",
        resource_type="ops_approval",
        resource_id=apr.id,
        ip_address=ip_address,
    )
    return apr


async def decide_approval(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    approval_id: str,
    decision: str,
    note: str,
    ip_address: str | None = None,
) -> OpsApproval:
    apr = await get_org_record_or_404(
        session,
        OpsApproval,
        organization_id=organization_id,
        record_id=approval_id,
        entity_name="Approval",
    )
    apr.status = decision
    apr.decided_by_user_id = actor_user_id
    apr.decision_note = note.strip()
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=f"operations.approval.{decision}",
        resource_type="ops_approval",
        resource_id=apr.id,
        ip_address=ip_address,
    )
    return apr
