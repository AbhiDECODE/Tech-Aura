from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.module_helpers import get_org_record_or_404
from app.core.security import OrganizationContext, require_permission
from app.modules.workflows.models import (
    WorkflowApproval,
    WorkflowDeadLetter,
    WorkflowDefinition,
    WorkflowExecution,
    WorkflowStepLog,
    WorkflowVersion,
)
from app.modules.workflows.schemas import (
    DbEventEmitInput,
    DeadLetterOut,
    StepLogOut,
    TriggerWorkflowInput,
    UsageQuotaOut,
    UsageQuotaUpdateInput,
    WorkflowApprovalDecisionInput,
    WorkflowApprovalOut,
    WorkflowCreateInput,
    WorkflowExecutionOut,
    WorkflowOut,
    WorkflowSaveVersionInput,
    WorkflowVersionOut,
)
from app.modules.workflows.service import (
    build_demo_workflow_payload,
    cancel_workflow_execution,
    create_workflow,
    decide_workflow_approval,
    dispatch_database_event_workflows,
    get_or_create_usage_quota,
    get_workflow_with_version,
    list_dead_letters,
    list_executions,
    list_step_logs,
    list_workflow_approvals,
    list_workflow_versions,
    list_workflows,
    replay_dead_letter,
    run_scheduler_tick,
    save_workflow_version,
    toggle_workflow_active,
    trigger_webhook_workflow,
    trigger_workflow_execution,
    update_usage_quota,
)

router = APIRouter(prefix="/workflows", tags=["workflows"])


def _to_version_out(ver: WorkflowVersion) -> WorkflowVersionOut:
    return WorkflowVersionOut(
        id=ver.id,
        workflow_id=ver.workflow_id,
        version_number=ver.version_number,
        nodes=list(ver.nodes_json),
        edges=list(ver.edges_json),
        settings=dict(ver.settings_json),
        created_by_user_id=ver.created_by_user_id,
        created_at=ver.created_at,
    )


def _to_workflow_out(
    wf: WorkflowDefinition,
    version: WorkflowVersion | None = None,
    webhook_token: str | None = None,
) -> WorkflowOut:
    return WorkflowOut(
        id=wf.id,
        organization_id=wf.organization_id,
        name=wf.name,
        slug=wf.slug,
        description=wf.description,
        trigger_type=wf.trigger_type,
        schedule_cron=wf.schedule_cron,
        db_event_name=wf.db_event_name,
        is_active=wf.is_active,
        latest_version_number=wf.latest_version_number,
        active_version_id=wf.active_version_id,
        active_version=_to_version_out(version) if version else None,
        webhook_token=webhook_token,
        created_at=wf.created_at,
        updated_at=wf.updated_at,
    )


def _to_step_out(step: WorkflowStepLog) -> StepLogOut:
    return StepLogOut(
        id=step.id,
        node_id=step.node_id,
        node_type=step.node_type,
        node_label=step.node_label,
        attempt=step.attempt,
        status=step.status,
        input=dict(step.input_json),
        output=dict(step.output_json),
        error_message=step.error_message,
        duration_ms=step.duration_ms,
        created_at=step.created_at,
    )


def _to_execution_out(
    exe: WorkflowExecution,
    steps: list[WorkflowStepLog] | None = None,
) -> WorkflowExecutionOut:
    return WorkflowExecutionOut(
        id=exe.id,
        organization_id=exe.organization_id,
        workflow_id=exe.workflow_id,
        version_id=exe.version_id,
        trigger_type=exe.trigger_type,
        idempotency_key=exe.idempotency_key,
        job_id=exe.job_id,
        status=exe.status,
        current_node_id=exe.current_node_id,
        cancel_requested=exe.cancel_requested,
        attempt=exe.attempt,
        max_attempts=exe.max_attempts,
        input_payload=dict(exe.input_payload_json),
        context=dict(exe.context_json),
        output=dict(exe.output_json),
        error_message=exe.error_message,
        started_at=exe.started_at,
        finished_at=exe.finished_at,
        created_at=exe.created_at,
        step_logs=[_to_step_out(s) for s in (steps or [])],
    )


def _to_approval_out(apr: WorkflowApproval) -> WorkflowApprovalOut:
    return WorkflowApprovalOut(
        id=apr.id,
        organization_id=apr.organization_id,
        execution_id=apr.execution_id,
        step_log_id=apr.step_log_id,
        node_id=apr.node_id,
        title=apr.title,
        required_permission=apr.required_permission,
        payload=dict(apr.payload_json),
        status=apr.status,
        decided_by_user_id=apr.decided_by_user_id,
        decision_note=apr.decision_note,
        decided_at=apr.decided_at,
        created_at=apr.created_at,
    )


def _to_dlq_out(dlq: WorkflowDeadLetter) -> DeadLetterOut:
    return DeadLetterOut(
        id=dlq.id,
        organization_id=dlq.organization_id,
        execution_id=dlq.execution_id,
        workflow_id=dlq.workflow_id,
        last_node_id=dlq.last_node_id,
        failure_reason=dlq.failure_reason,
        payload=dict(dlq.payload_json),
        attempts=dlq.attempts,
        resolved=dlq.resolved,
        created_at=dlq.created_at,
    )


@router.get("", response_model=list[WorkflowOut])
async def list_workflows_route(
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[WorkflowOut]:
    rows = await list_workflows(session, context.organization_id)
    results: list[WorkflowOut] = []
    for wf in rows:
        _, ver = await get_workflow_with_version(
            session,
            organization_id=context.organization_id,
            workflow_id=wf.id,
        )
        results.append(_to_workflow_out(wf, ver))
    return results


@router.post("", response_model=WorkflowOut, status_code=status.HTTP_201_CREATED)
async def create_workflow_route(
    payload: WorkflowCreateInput,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> WorkflowOut:
    wf, ver, webhook_token = await create_workflow(
        session,
        context=context,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return _to_workflow_out(wf, ver, webhook_token=webhook_token)


@router.post("/seed-demo", response_model=WorkflowOut, status_code=status.HTTP_201_CREATED)
async def seed_demo_workflow_route(
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> WorkflowOut:
    wf, ver, _ = await create_workflow(
        session,
        context=context,
        payload=build_demo_workflow_payload(),
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return _to_workflow_out(wf, ver)


@router.get("/quota", response_model=UsageQuotaOut)
async def get_usage_quota_route(
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UsageQuotaOut:
    quota = await get_or_create_usage_quota(session, context.organization_id)
    workflows = await list_workflows(session, context.organization_id)
    await session.commit()
    return UsageQuotaOut(
        organization_id=quota.organization_id,
        period_ym=quota.period_ym,
        max_workflows=quota.max_workflows,
        max_monthly_executions=quota.max_monthly_executions,
        executions_used=quota.executions_used,
        workflows_count=len(workflows),
    )


@router.put("/quota", response_model=UsageQuotaOut)
async def update_usage_quota_route(
    payload: UsageQuotaUpdateInput,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("organization:manage"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UsageQuotaOut:
    quota = await update_usage_quota(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    workflows = await list_workflows(session, context.organization_id)
    await session.commit()
    return UsageQuotaOut(
        organization_id=quota.organization_id,
        period_ym=quota.period_ym,
        max_workflows=quota.max_workflows,
        max_monthly_executions=quota.max_monthly_executions,
        executions_used=quota.executions_used,
        workflows_count=len(workflows),
    )


@router.get("/executions", response_model=list[WorkflowExecutionOut])
async def list_executions_route(
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    workflow_id: Annotated[str | None, Query()] = None,
) -> list[WorkflowExecutionOut]:
    rows = await list_executions(session, context.organization_id, workflow_id=workflow_id)
    outs: list[WorkflowExecutionOut] = []
    for exe in rows:
        steps = await list_step_logs(
            session,
            organization_id=context.organization_id,
            execution_id=exe.id,
        )
        outs.append(_to_execution_out(exe, steps))
    return outs


@router.get("/executions/{execution_id}", response_model=WorkflowExecutionOut)
async def get_execution_route(
    execution_id: str,
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> WorkflowExecutionOut:
    exe = await get_org_record_or_404(
        session,
        WorkflowExecution,
        organization_id=context.organization_id,
        record_id=execution_id,
        entity_name="Workflow execution",
    )
    steps = await list_step_logs(
        session,
        organization_id=context.organization_id,
        execution_id=exe.id,
    )
    return _to_execution_out(exe, steps)


@router.post("/executions/{execution_id}/cancel", response_model=WorkflowExecutionOut)
async def cancel_execution_route(
    execution_id: str,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:execute"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> WorkflowExecutionOut:
    exe = await cancel_workflow_execution(
        session,
        context=context,
        execution_id=execution_id,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    steps = await list_step_logs(
        session,
        organization_id=context.organization_id,
        execution_id=exe.id,
    )
    return _to_execution_out(exe, steps)


@router.get("/approvals", response_model=list[WorkflowApprovalOut])
async def list_workflow_approvals_route(
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[WorkflowApprovalOut]:
    rows = await list_workflow_approvals(session, context.organization_id)
    return [_to_approval_out(r) for r in rows]


@router.post("/approvals/{approval_id}/decide", response_model=WorkflowExecutionOut)
async def decide_workflow_approval_route(
    approval_id: str,
    payload: WorkflowApprovalDecisionInput,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:approve"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> WorkflowExecutionOut:
    _, exe = await decide_workflow_approval(
        session,
        context=context,
        approval_id=approval_id,
        decision=payload.decision,
        note=payload.note,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    steps = await list_step_logs(
        session,
        organization_id=context.organization_id,
        execution_id=exe.id,
    )
    return _to_execution_out(exe, steps)


@router.get("/dead-letters", response_model=list[DeadLetterOut])
async def list_dead_letters_route(
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[DeadLetterOut]:
    rows = await list_dead_letters(session, context.organization_id)
    return [_to_dlq_out(r) for r in rows]


@router.post("/dead-letters/{dead_letter_id}/replay", response_model=WorkflowExecutionOut)
async def replay_dead_letter_route(
    dead_letter_id: str,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:execute"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> WorkflowExecutionOut:
    exe = await replay_dead_letter(
        session,
        context=context,
        dead_letter_id=dead_letter_id,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    steps = await list_step_logs(
        session,
        organization_id=context.organization_id,
        execution_id=exe.id,
    )
    return _to_execution_out(exe, steps)


@router.post("/events/database", response_model=list[WorkflowExecutionOut])
async def emit_database_event_route(
    payload: DbEventEmitInput,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:execute"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[WorkflowExecutionOut]:
    runs = await dispatch_database_event_workflows(
        session,
        context=context,
        event_name=payload.event_name,
        payload=payload.payload,
        idempotency_prefix=payload.idempotency_key,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return [_to_execution_out(r) for r in runs]


@router.post("/scheduler/tick", response_model=list[WorkflowExecutionOut])
async def scheduler_tick_route(
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:execute"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[WorkflowExecutionOut]:
    runs = await run_scheduler_tick(
        session,
        context=context,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return [_to_execution_out(r) for r in runs]


@router.get("/{workflow_id}", response_model=WorkflowOut)
async def get_workflow_route(
    workflow_id: str,
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> WorkflowOut:
    wf, ver = await get_workflow_with_version(
        session,
        organization_id=context.organization_id,
        workflow_id=workflow_id,
    )
    return _to_workflow_out(wf, ver)


@router.get("/{workflow_id}/versions", response_model=list[WorkflowVersionOut])
async def list_versions_route(
    workflow_id: str,
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[WorkflowVersionOut]:
    versions = await list_workflow_versions(
        session,
        organization_id=context.organization_id,
        workflow_id=workflow_id,
    )
    return [_to_version_out(v) for v in versions]


@router.put("/{workflow_id}/versions", response_model=WorkflowOut)
async def save_version_route(
    workflow_id: str,
    payload: WorkflowSaveVersionInput,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> WorkflowOut:
    wf, ver = await save_workflow_version(
        session,
        context=context,
        workflow_id=workflow_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return _to_workflow_out(wf, ver)


@router.patch("/{workflow_id}/activation", response_model=WorkflowOut)
async def toggle_activation_route(
    workflow_id: str,
    is_active: Annotated[bool, Query()],
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> WorkflowOut:
    wf = await toggle_workflow_active(
        session,
        context=context,
        workflow_id=workflow_id,
        is_active=is_active,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    _, ver = await get_workflow_with_version(
        session,
        organization_id=context.organization_id,
        workflow_id=wf.id,
    )
    return _to_workflow_out(wf, ver)


@router.post("/{workflow_id}/trigger", response_model=WorkflowExecutionOut)
async def trigger_workflow_route(
    workflow_id: str,
    payload: TriggerWorkflowInput,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:execute"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> WorkflowExecutionOut:
    exe = await trigger_workflow_execution(
        session,
        context=context,
        workflow_id=workflow_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    steps = await list_step_logs(
        session,
        organization_id=context.organization_id,
        execution_id=exe.id,
    )
    return _to_execution_out(exe, steps)


@router.post("/{workflow_id}/webhook", response_model=WorkflowExecutionOut)
async def trigger_webhook_route(
    workflow_id: str,
    payload: dict[str, object],
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("workflows:execute"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    x_auraflow_token: Annotated[str, Header(alias="X-AuraFlow-Token")],
    x_idempotency_key: Annotated[str | None, Header(alias="X-Idempotency-Key")] = None,
) -> WorkflowExecutionOut:
    exe = await trigger_webhook_workflow(
        session,
        context=context,
        workflow_id=workflow_id,
        webhook_token=x_auraflow_token,
        payload=dict(payload),
        idempotency_key=x_idempotency_key,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    steps = await list_step_logs(
        session,
        organization_id=context.organization_id,
        execution_id=exe.id,
    )
    return _to_execution_out(exe, steps)
