from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from arq import create_pool
from arq.connections import RedisSettings
from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import (
    AuthorizationError,
    ConflictError,
    DomainValidationError,
    NotFoundError,
    RateLimitExceededError,
    ServiceUnavailableError,
)
from app.core.module_helpers import get_org_record_or_404
from app.core.security import OrganizationContext
from app.modules.workflows.engine import execute_workflow_graph
from app.modules.workflows.models import (
    WorkflowApproval,
    WorkflowDeadLetter,
    WorkflowDefinition,
    WorkflowExecution,
    WorkflowStepLog,
    WorkflowUsageQuota,
    WorkflowVersion,
)
from app.modules.workflows.schemas import (
    TriggerWorkflowInput,
    UsageQuotaUpdateInput,
    WorkflowCreateInput,
    WorkflowSaveVersionInput,
)
from app.modules.workflows.validator import validate_workflow_graph
from app.services.audit_service import record_audit_event


def _current_period_ym() -> str:
    return datetime.now(UTC).strftime("%Y-%m")


def _hash_webhook_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


async def get_or_create_usage_quota(
    session: AsyncSession,
    organization_id: str,
) -> WorkflowUsageQuota:
    period = _current_period_ym()
    stmt = select(WorkflowUsageQuota).where(
        WorkflowUsageQuota.organization_id == organization_id,
        WorkflowUsageQuota.period_ym == period,
    )
    quota = (await session.execute(stmt)).scalar_one_or_none()
    if quota is None:
        quota = WorkflowUsageQuota(
            organization_id=organization_id,
            period_ym=period,
            max_workflows=50,
            max_monthly_executions=2000,
            executions_used=0,
        )
        session.add(quota)
        await session.flush()
    return quota


async def update_usage_quota(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: UsageQuotaUpdateInput,
    ip_address: str | None = None,
) -> WorkflowUsageQuota:
    quota = await get_or_create_usage_quota(session, organization_id)
    quota.max_workflows = payload.max_workflows
    quota.max_monthly_executions = payload.max_monthly_executions
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="workflow.quota.updated",
        resource_type="workflow_usage_quota",
        resource_id=quota.id,
        ip_address=ip_address,
        metadata={
            "max_workflows": quota.max_workflows,
            "max_monthly_executions": quota.max_monthly_executions,
        },
    )
    return quota


async def list_workflows(session: AsyncSession, organization_id: str) -> list[WorkflowDefinition]:
    stmt = (
        select(WorkflowDefinition)
        .where(WorkflowDefinition.organization_id == organization_id)
        .order_by(desc(WorkflowDefinition.updated_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def get_workflow_with_version(
    session: AsyncSession,
    *,
    organization_id: str,
    workflow_id: str,
) -> tuple[WorkflowDefinition, WorkflowVersion | None]:
    wf = await get_org_record_or_404(
        session,
        WorkflowDefinition,
        organization_id=organization_id,
        record_id=workflow_id,
        entity_name="Workflow",
    )
    version: WorkflowVersion | None = None
    if wf.active_version_id:
        version = (
            await session.execute(
                select(WorkflowVersion).where(
                    WorkflowVersion.organization_id == organization_id,
                    WorkflowVersion.id == wf.active_version_id,
                )
            )
        ).scalar_one_or_none()
    return wf, version


async def create_workflow(
    session: AsyncSession,
    *,
    context: OrganizationContext,
    payload: WorkflowCreateInput,
    ip_address: str | None = None,
) -> tuple[WorkflowDefinition, WorkflowVersion, str | None]:
    quota = await get_or_create_usage_quota(session, context.organization_id)
    existing = await list_workflows(session, context.organization_id)
    if len(existing) >= quota.max_workflows:
        raise RateLimitExceededError(
            f"Organization workflow quota reached ({quota.max_workflows})."
        )

    trigger_type, cron, db_event = validate_workflow_graph(payload.nodes, payload.edges)
    raw_webhook_token = (
        f"whsec_{secrets.token_urlsafe(24)}" if trigger_type == "webhook_trigger" else None
    )

    wf = WorkflowDefinition(
        organization_id=context.organization_id,
        name=payload.name.strip(),
        slug=payload.slug.strip().lower(),
        description=payload.description.strip(),
        trigger_type=trigger_type,
        schedule_cron=cron,
        db_event_name=db_event,
        webhook_token_hash=_hash_webhook_token(raw_webhook_token) if raw_webhook_token else None,
        is_active=payload.is_active,
        latest_version_number=1,
        created_by_user_id=context.user_id,
    )
    session.add(wf)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise ConflictError("Workflow slug already exists in organization.") from exc

    ver = WorkflowVersion(
        organization_id=context.organization_id,
        workflow_id=wf.id,
        version_number=1,
        nodes_json=[n.model_dump(mode="json") for n in payload.nodes],
        edges_json=[e.model_dump(mode="json") for e in payload.edges],
        settings_json=payload.settings.model_dump(mode="json"),
        created_by_user_id=context.user_id,
    )
    session.add(ver)
    await session.flush()
    wf.active_version_id = ver.id
    await session.flush()

    await record_audit_event(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        action="workflow.created",
        resource_type="workflow",
        resource_id=wf.id,
        ip_address=ip_address,
        metadata={"slug": wf.slug, "trigger_type": trigger_type, "version": 1},
    )
    return wf, ver, raw_webhook_token


async def save_workflow_version(
    session: AsyncSession,
    *,
    context: OrganizationContext,
    workflow_id: str,
    payload: WorkflowSaveVersionInput,
    ip_address: str | None = None,
) -> tuple[WorkflowDefinition, WorkflowVersion]:
    wf = await get_org_record_or_404(
        session,
        WorkflowDefinition,
        organization_id=context.organization_id,
        record_id=workflow_id,
        entity_name="Workflow",
    )
    trigger_type, cron, db_event = validate_workflow_graph(payload.nodes, payload.edges)
    next_version = wf.latest_version_number + 1

    ver = WorkflowVersion(
        organization_id=context.organization_id,
        workflow_id=wf.id,
        version_number=next_version,
        nodes_json=[n.model_dump(mode="json") for n in payload.nodes],
        edges_json=[e.model_dump(mode="json") for e in payload.edges],
        settings_json=payload.settings.model_dump(mode="json"),
        created_by_user_id=context.user_id,
    )
    session.add(ver)
    await session.flush()

    wf.latest_version_number = next_version
    wf.active_version_id = ver.id
    wf.trigger_type = trigger_type
    wf.schedule_cron = cron
    wf.db_event_name = db_event
    if payload.description is not None:
        wf.description = payload.description.strip()
    if payload.is_active is not None:
        wf.is_active = payload.is_active
    await session.flush()

    await record_audit_event(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        action="workflow.version.saved",
        resource_type="workflow_version",
        resource_id=ver.id,
        ip_address=ip_address,
        metadata={"workflow_id": wf.id, "version_number": next_version},
    )
    return wf, ver


async def toggle_workflow_active(
    session: AsyncSession,
    *,
    context: OrganizationContext,
    workflow_id: str,
    is_active: bool,
    ip_address: str | None = None,
) -> WorkflowDefinition:
    wf = await get_org_record_or_404(
        session,
        WorkflowDefinition,
        organization_id=context.organization_id,
        record_id=workflow_id,
        entity_name="Workflow",
    )
    wf.is_active = is_active
    await session.flush()
    await record_audit_event(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        action="workflow.activated" if is_active else "workflow.deactivated",
        resource_type="workflow",
        resource_id=wf.id,
        ip_address=ip_address,
    )
    return wf


async def list_workflow_versions(
    session: AsyncSession,
    *,
    organization_id: str,
    workflow_id: str,
) -> list[WorkflowVersion]:
    await get_org_record_or_404(
        session,
        WorkflowDefinition,
        organization_id=organization_id,
        record_id=workflow_id,
        entity_name="Workflow",
    )
    stmt = (
        select(WorkflowVersion)
        .where(
            WorkflowVersion.organization_id == organization_id,
            WorkflowVersion.workflow_id == workflow_id,
        )
        .order_by(desc(WorkflowVersion.version_number))
    )
    return list((await session.execute(stmt)).scalars().all())


async def trigger_workflow_execution(
    session: AsyncSession,
    *,
    context: OrganizationContext,
    workflow_id: str,
    payload: TriggerWorkflowInput,
    trigger_type_override: str | None = None,
    ip_address: str | None = None,
) -> WorkflowExecution:
    wf = await get_org_record_or_404(
        session,
        WorkflowDefinition,
        organization_id=context.organization_id,
        record_id=workflow_id,
        entity_name="Workflow",
    )
    if not wf.is_active:
        raise DomainValidationError("Workflow is currently deactivated.")
    if not wf.active_version_id:
        raise DomainValidationError("Workflow has no active published version.")

    idempotency_key = payload.idempotency_key or f"run_{uuid4().hex}"
    existing_exec = (
        await session.execute(
            select(WorkflowExecution).where(
                WorkflowExecution.organization_id == context.organization_id,
                WorkflowExecution.idempotency_key == idempotency_key,
            )
        )
    ).scalar_one_or_none()
    if existing_exec is not None:
        return existing_exec

    quota = await get_or_create_usage_quota(session, context.organization_id)
    if quota.executions_used >= quota.max_monthly_executions:
        raise RateLimitExceededError(
            f"Monthly workflow execution quota exhausted ({quota.max_monthly_executions})."
        )

    ver = (
        await session.execute(
            select(WorkflowVersion).where(
                WorkflowVersion.organization_id == context.organization_id,
                WorkflowVersion.id == wf.active_version_id,
            )
        )
    ).scalar_one()

    max_attempts = int(ver.settings_json.get("max_attempts", 3))
    job_id = f"wfjob_{uuid4().hex}" if payload.run_async else None
    execution = WorkflowExecution(
        organization_id=context.organization_id,
        workflow_id=wf.id,
        version_id=ver.id,
        triggered_by_user_id=context.user_id,
        trigger_type=trigger_type_override or wf.trigger_type,
        idempotency_key=idempotency_key,
        job_id=job_id,
        status="queued",
        max_attempts=max_attempts,
        input_payload_json=payload.payload,
        context_json={"trigger": payload.payload, "data": payload.payload, "steps": {}},
    )
    session.add(execution)
    quota.executions_used += 1
    await session.flush()

    await record_audit_event(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        action="workflow.execution.triggered",
        resource_type="workflow_execution",
        resource_id=execution.id,
        ip_address=ip_address,
        metadata={"workflow_id": wf.id, "idempotency_key": idempotency_key, "async": payload.run_async},
    )

    if payload.run_async:
        settings = get_settings()
        try:
            pool = await create_pool(RedisSettings.from_dsn(settings.redis_url))
            try:
                await pool.enqueue_job(
                    "execute_workflow_job",
                    context.organization_id,
                    execution.id,
                    context.user_id,
                    sorted(context.permissions),
                    _job_id=job_id,
                )
            finally:
                await pool.aclose()
        except Exception as exc:
            raise ServiceUnavailableError(
                "Redis workflow queue unavailable for async dispatch.",
                code="workflow_queue_unavailable",
            ) from exc
        return execution

    return await execute_workflow_graph(session, context=context, execution=execution)


async def trigger_webhook_workflow(
    session: AsyncSession,
    *,
    context: OrganizationContext,
    workflow_id: str,
    webhook_token: str,
    payload: dict[str, Any],
    idempotency_key: str | None = None,
    ip_address: str | None = None,
) -> WorkflowExecution:
    wf = await get_org_record_or_404(
        session,
        WorkflowDefinition,
        organization_id=context.organization_id,
        record_id=workflow_id,
        entity_name="Workflow",
    )
    if wf.trigger_type != "webhook_trigger":
        raise DomainValidationError("Workflow does not expose a Webhook Trigger.")
    if not wf.webhook_token_hash or _hash_webhook_token(webhook_token) != wf.webhook_token_hash:
        raise AuthorizationError("Invalid webhook signature token.", code="invalid_webhook_token")

    return await trigger_workflow_execution(
        session,
        context=context,
        workflow_id=wf.id,
        payload=TriggerWorkflowInput(
            idempotency_key=idempotency_key,
            payload=payload,
            run_async=False,
        ),
        trigger_type_override="webhook_trigger",
        ip_address=ip_address,
    )


async def dispatch_database_event_workflows(
    session: AsyncSession,
    *,
    context: OrganizationContext,
    event_name: str,
    payload: dict[str, Any],
    idempotency_prefix: str | None = None,
    ip_address: str | None = None,
) -> list[WorkflowExecution]:
    stmt = select(WorkflowDefinition).where(
        WorkflowDefinition.organization_id == context.organization_id,
        WorkflowDefinition.is_active.is_(True),
        WorkflowDefinition.trigger_type == "database_event_trigger",
        WorkflowDefinition.db_event_name == event_name.strip(),
    )
    matching = list((await session.execute(stmt)).scalars().all())
    runs: list[WorkflowExecution] = []
    for wf in matching:
        idem = f"{idempotency_prefix}:{wf.id}" if idempotency_prefix else None
        run = await trigger_workflow_execution(
            session,
            context=context,
            workflow_id=wf.id,
            payload=TriggerWorkflowInput(idempotency_key=idem, payload=payload),
            trigger_type_override="database_event_trigger",
            ip_address=ip_address,
        )
        runs.append(run)
    return runs


async def run_scheduler_tick(
    session: AsyncSession,
    *,
    context: OrganizationContext,
    ip_address: str | None = None,
) -> list[WorkflowExecution]:
    stmt = select(WorkflowDefinition).where(
        WorkflowDefinition.organization_id == context.organization_id,
        WorkflowDefinition.is_active.is_(True),
        WorkflowDefinition.trigger_type == "schedule_trigger",
    )
    scheduled = list((await session.execute(stmt)).scalars().all())
    now = datetime.now(UTC)
    runs: list[WorkflowExecution] = []
    for wf in scheduled:
        idem = f"sched:{wf.id}:{now.strftime('%Y%m%d%H%M')}"
        run = await trigger_workflow_execution(
            session,
            context=context,
            workflow_id=wf.id,
            payload=TriggerWorkflowInput(
                idempotency_key=idem,
                payload={"scheduled_at": now.isoformat(), "cron": wf.schedule_cron},
            ),
            trigger_type_override="schedule_trigger",
            ip_address=ip_address,
        )
        wf.last_scheduled_run_at = now
        runs.append(run)
    await session.flush()
    return runs


async def cancel_workflow_execution(
    session: AsyncSession,
    *,
    context: OrganizationContext,
    execution_id: str,
    ip_address: str | None = None,
) -> WorkflowExecution:
    exe = await get_org_record_or_404(
        session,
        WorkflowExecution,
        organization_id=context.organization_id,
        record_id=execution_id,
        entity_name="Workflow execution",
    )
    if exe.status in {"completed", "failed", "dead_letter", "cancelled"}:
        raise ConflictError(f"Cannot cancel execution in terminal state '{exe.status}'.")

    exe.cancel_requested = True
    if exe.status in {"queued", "awaiting_approval", "running"}:
        exe.status = "cancelled"
        exe.finished_at = datetime.now(UTC)
        exe.error_message = f"Cancelled by user {context.user_id}."

        pending_aprs = list(
            (
                await session.execute(
                    select(WorkflowApproval).where(
                        WorkflowApproval.organization_id == context.organization_id,
                        WorkflowApproval.execution_id == exe.id,
                        WorkflowApproval.status == "pending",
                    )
                )
            )
            .scalars()
            .all()
        )
        for apr in pending_aprs:
            apr.status = "rejected"
            apr.decided_by_user_id = context.user_id
            apr.decision_note = "Cancelled with workflow execution."
            apr.decided_at = datetime.now(UTC)

    await session.flush()
    await record_audit_event(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        action="workflow.execution.cancelled",
        resource_type="workflow_execution",
        resource_id=exe.id,
        ip_address=ip_address,
    )
    return exe


async def decide_workflow_approval(
    session: AsyncSession,
    *,
    context: OrganizationContext,
    approval_id: str,
    decision: str,
    note: str,
    ip_address: str | None = None,
) -> tuple[WorkflowApproval, WorkflowExecution]:
    apr = await get_org_record_or_404(
        session,
        WorkflowApproval,
        organization_id=context.organization_id,
        record_id=approval_id,
        entity_name="Workflow approval",
    )
    if apr.status != "pending":
        raise ConflictError(f"Workflow approval is already '{apr.status}'.")
    if apr.required_permission not in context.permissions:
        raise AuthorizationError(
            f"Missing permission '{apr.required_permission}' to decide this workflow gate.",
            code="workflow_approval_permission_denied",
        )

    exe = await get_org_record_or_404(
        session,
        WorkflowExecution,
        organization_id=context.organization_id,
        record_id=apr.execution_id,
        entity_name="Workflow execution",
    )
    apr.status = decision
    apr.decided_by_user_id = context.user_id
    apr.decision_note = note.strip()
    apr.decided_at = datetime.now(UTC)
    await session.flush()

    await record_audit_event(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        action=f"workflow.approval.{decision}",
        resource_type="workflow_approval",
        resource_id=apr.id,
        ip_address=ip_address,
        metadata={"execution_id": exe.id, "node_id": apr.node_id},
    )

    if decision == "rejected":
        exe.status = "cancelled"
        exe.error_message = f"Approval rejected at node '{apr.node_id}': {apr.decision_note}"
        exe.finished_at = datetime.now(UTC)
        await session.flush()
        return apr, exe

    # Resume execution at the approved Human Approval node so its completion + downstream run
    ctx = dict(exe.context_json)
    approved = list(ctx.get("_approved_nodes", []))
    if apr.node_id not in approved:
        approved.append(apr.node_id)
    ctx["_approved_nodes"] = approved
    exe.context_json = ctx
    await session.flush()

    resumed_exe = await execute_workflow_graph(
        session,
        context=context,
        execution=exe,
        start_node_ids=[apr.node_id],
    )
    return apr, resumed_exe


async def replay_dead_letter(
    session: AsyncSession,
    *,
    context: OrganizationContext,
    dead_letter_id: str,
    ip_address: str | None = None,
) -> WorkflowExecution:
    dlq = await get_org_record_or_404(
        session,
        WorkflowDeadLetter,
        organization_id=context.organization_id,
        record_id=dead_letter_id,
        entity_name="Dead-letter record",
    )
    if dlq.resolved:
        raise ConflictError("Dead-letter item has already been replayed.")
    dlq.resolved = True
    input_data = dict(dlq.payload_json.get("input", {}))
    await record_audit_event(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        action="workflow.dead_letter.replayed",
        resource_type="workflow_dead_letter",
        resource_id=dlq.id,
        ip_address=ip_address,
    )
    return await trigger_workflow_execution(
        session,
        context=context,
        workflow_id=dlq.workflow_id,
        payload=TriggerWorkflowInput(payload=input_data, run_async=False),
        ip_address=ip_address,
    )


async def list_executions(
    session: AsyncSession,
    organization_id: str,
    workflow_id: str | None = None,
) -> list[WorkflowExecution]:
    stmt = select(WorkflowExecution).where(WorkflowExecution.organization_id == organization_id)
    if workflow_id is not None:
        stmt = stmt.where(WorkflowExecution.workflow_id == workflow_id)
    stmt = stmt.order_by(desc(WorkflowExecution.created_at)).limit(50)
    return list((await session.execute(stmt)).scalars().all())


async def list_step_logs(
    session: AsyncSession,
    *,
    organization_id: str,
    execution_id: str,
) -> list[WorkflowStepLog]:
    stmt = (
        select(WorkflowStepLog)
        .where(
            WorkflowStepLog.organization_id == organization_id,
            WorkflowStepLog.execution_id == execution_id,
        )
        .order_by(WorkflowStepLog.created_at.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def list_workflow_approvals(
    session: AsyncSession,
    organization_id: str,
) -> list[WorkflowApproval]:
    stmt = (
        select(WorkflowApproval)
        .where(WorkflowApproval.organization_id == organization_id)
        .order_by(desc(WorkflowApproval.created_at))
        .limit(50)
    )
    return list((await session.execute(stmt)).scalars().all())


async def list_dead_letters(
    session: AsyncSession,
    organization_id: str,
) -> list[WorkflowDeadLetter]:
    stmt = (
        select(WorkflowDeadLetter)
        .where(WorkflowDeadLetter.organization_id == organization_id)
        .order_by(desc(WorkflowDeadLetter.created_at))
        .limit(50)
    )
    return list((await session.execute(stmt)).scalars().all())


def build_demo_workflow_payload() -> WorkflowCreateInput:
    """Create the flagship end-to-end AURAFLOW demonstration workflow."""
    return WorkflowCreateInput.model_validate(
        {
            "name": "Enterprise Spend & AI Executive Review",
            "slug": f"enterprise-spend-review-{uuid4().hex[:6]}",
            "description": (
                "Normalizes incoming deal/spend payloads, evaluates high-value thresholds, "
                "consults the Finance AI Agent, pauses for human approval, dispatches email & "
                "executive notifications, and closes cleanly."
            ),
            "is_active": True,
            "settings": {
                "max_attempts": 3,
                "backoff_base_seconds": 0.05,
                "timeout_seconds": 25,
                "require_approval_for_external": True,
            },
            "nodes": [
                {
                    "id": "n_trigger",
                    "type": "manual_trigger",
                    "label": "Manual Intake Trigger",
                    "position": {"x": 60, "y": 180},
                    "config": {},
                },
                {
                    "id": "n_transform",
                    "type": "data_transformation",
                    "label": "Normalize Request Payload",
                    "position": {"x": 300, "y": 180},
                    "config": {
                        "operations": [
                            {"op": "pick", "source": "trigger.amount", "target": "amount"},
                            {
                                "op": "template",
                                "template": "Request from {{trigger.requester}} for ${{trigger.amount}}",
                                "target": "summary_line",
                            },
                        ]
                    },
                },
                {
                    "id": "n_branch",
                    "type": "conditional_branch",
                    "label": "Amount >= $5,000?",
                    "position": {"x": 560, "y": 180},
                    "config": {"field": "data.amount", "operator": "gte", "value": 5000},
                },
                {
                    "id": "n_ai",
                    "type": "ai_agent",
                    "label": "Finance AI Risk Review",
                    "position": {"x": 820, "y": 80},
                    "config": {
                        "agent_key": "finance_agent",
                        "prompt_template": "Review financial risk for: {{data.summary_line}}",
                        "include_rag": True,
                    },
                },
                {
                    "id": "n_approve",
                    "type": "human_approval",
                    "label": "CFO Human Approval",
                    "position": {"x": 1080, "y": 80},
                    "config": {
                        "title": "Approve spend request: {{data.summary_line}}",
                        "required_permission": "workflows:approve",
                    },
                },
                {
                    "id": "n_email",
                    "type": "email_action",
                    "label": "Send Approval Receipt Email",
                    "position": {"x": 1340, "y": 80},
                    "config": {
                        "to": "finance-ops@techaura.dev",
                        "subject": "Approved: {{data.summary_line}}",
                        "body": "Executive sign-off recorded.",
                    },
                },
                {
                    "id": "n_notify_fast",
                    "type": "notification",
                    "label": "Auto-Cleared Notification",
                    "position": {"x": 820, "y": 290},
                    "config": {
                        "channel": "ops-feed",
                        "message": "Fast-tracked below $5k threshold: {{data.summary_line}}",
                    },
                },
                {
                    "id": "n_end",
                    "type": "end_workflow",
                    "label": "End Workflow",
                    "position": {"x": 1600, "y": 180},
                    "config": {"output_template": "Completed: {{data.summary_line}}"},
                },
            ],
            "edges": [
                {"id": "e1", "source": "n_trigger", "target": "n_transform"},
                {"id": "e2", "source": "n_transform", "target": "n_branch"},
                {"id": "e3", "source": "n_branch", "target": "n_ai", "source_handle": "true", "label": "True"},
                {"id": "e4", "source": "n_ai", "target": "n_approve"},
                {"id": "e5", "source": "n_approve", "target": "n_email"},
                {"id": "e6", "source": "n_email", "target": "n_end"},
                {"id": "e7", "source": "n_branch", "target": "n_notify_fast", "source_handle": "false", "label": "False"},
                {"id": "e8", "source": "n_notify_fast", "target": "n_end"},
            ],
        }
    )
