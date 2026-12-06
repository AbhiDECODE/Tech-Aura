from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import set_organization_rls_context
from app.core.security import OrganizationContext
from app.modules.workflows.engine import execute_workflow_graph
from app.modules.workflows.models import WorkflowDefinition, WorkflowExecution
from app.modules.workflows.service import run_scheduler_tick
from worker.config import get_worker_settings

logger = logging.getLogger("techaura.worker.workflows")


async def execute_workflow_job(
    _ctx: dict[str, Any],
    organization_id: str,
    execution_id: str,
    actor_user_id: str,
    permission_codes: list[str],
) -> dict[str, object]:
    """Execute a queued AURAFLOW execution inside an RLS-scoped database transaction."""
    settings = get_worker_settings()
    engine = create_async_engine(settings.database_url)
    factory = async_sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    try:
        async with factory() as session:
            await set_organization_rls_context(session, organization_id)
            exe = (
                await session.execute(
                    select(WorkflowExecution).where(
                        WorkflowExecution.organization_id == organization_id,
                        WorkflowExecution.id == execution_id,
                    )
                )
            ).scalar_one_or_none()
            if exe is None:
                logger.warning(
                    "Workflow execution not found execution_id=%s org=%s",
                    execution_id,
                    organization_id,
                )
                return {"status": "not_found"}

            ctx = OrganizationContext(
                user_id=actor_user_id,
                supabase_user_id=actor_user_id,
                email="worker@techaura.internal",
                organization_id=organization_id,
                organization_slug=organization_id,
                membership_id="worker",
                role_id="worker",
                role_slug="worker",
                department_id=None,
                permissions=frozenset(permission_codes),
            )
            result_exe = await execute_workflow_graph(session, context=ctx, execution=exe)
            await session.commit()
            logger.info(
                "Completed AURAFLOW job execution_id=%s status=%s",
                result_exe.id,
                result_exe.status,
            )
            return {"execution_id": result_exe.id, "status": result_exe.status}
    finally:
        await engine.dispose()


async def scheduled_workflow_sweep(_ctx: dict[str, Any]) -> dict[str, int]:
    """Periodic worker sweep firing active schedule_trigger workflows per tenant."""
    settings = get_worker_settings()
    engine = create_async_engine(settings.database_url)
    factory = async_sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    triggered = 0
    try:
        async with factory() as session:
            orgs = list(
                (
                    await session.execute(
                        select(WorkflowDefinition.organization_id)
                        .where(
                            WorkflowDefinition.is_active.is_(True),
                            WorkflowDefinition.trigger_type == "schedule_trigger",
                        )
                        .distinct()
                    )
                )
                .scalars()
                .all()
            )
            for org_id in orgs:
                await set_organization_rls_context(session, org_id)
                ctx = OrganizationContext(
                    user_id="system_scheduler",
                    supabase_user_id="system_scheduler",
                    email="scheduler@techaura.internal",
                    organization_id=org_id,
                    organization_slug=org_id,
                    membership_id="scheduler",
                    role_id="scheduler",
                    role_slug="scheduler",
                    department_id=None,
                    permissions=frozenset({"workflows:read", "workflows:execute", "ai:invoke"}),
                )
                runs = await run_scheduler_tick(session, context=ctx)
                triggered += len(runs)
                await session.commit()
    finally:
        await engine.dispose()
    return {"triggered": triggered}
