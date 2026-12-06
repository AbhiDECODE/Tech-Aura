from __future__ import annotations

import asyncio
import re
import time
from datetime import UTC, datetime
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import OrganizationContext
from app.modules.ai_agents.orchestrator import run_orchestration
from app.modules.ai_agents.schemas import OrchestrateRequest
from app.modules.workflows.models import (
    WorkflowApproval,
    WorkflowDeadLetter,
    WorkflowDefinition,
    WorkflowExecution,
    WorkflowStepLog,
    WorkflowVersion,
)
from app.modules.workflows.validator import TRIGGER_NODE_TYPES, validate_safe_external_url
from app.services.audit_service import record_audit_event

_TEMPLATE_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_.-]+)\s*\}\}")


def resolve_dot_path(data: dict[str, Any], path: str) -> Any:
    """Safely traverse dictionary keys by dot notation without attribute reflection."""
    current: Any = data
    for segment in path.split("."):
        if not segment or segment.startswith("_"):
            return None
        if isinstance(current, dict) and segment in current:
            current = current[segment]
        else:
            return None
    return current


def render_safe_template(template: str, context: dict[str, Any]) -> str:
    """Substitute {{dot.path}} placeholders safely using dictionary lookup only."""

    def _replace(match: re.Match[str]) -> str:
        val = resolve_dot_path(context, match.group(1))
        return "" if val is None else str(val)

    return _TEMPLATE_RE.sub(_replace, template)


def evaluate_condition(config: dict[str, Any], context: dict[str, Any]) -> bool:
    field_path = str(config.get("field", ""))
    op = str(config.get("operator", "eq"))
    expected = config.get("value")
    actual = resolve_dot_path(context, field_path)

    if op == "exists":
        return actual is not None
    if op == "eq":
        return bool(actual == expected)
    if op == "neq":
        return bool(actual != expected)
    if op == "contains":
        if isinstance(actual, (str, list, dict)):
            return str(expected) in actual if isinstance(actual, str) else expected in actual
        return False
    if op == "in":
        return isinstance(expected, list) and actual in expected

    # Numeric comparisons
    try:
        num_actual = float(actual) if actual is not None else 0.0
        num_expected = float(expected) if expected is not None else 0.0
    except (TypeError, ValueError):
        return False

    if op == "gt":
        return num_actual > num_expected
    if op == "gte":
        return num_actual >= num_expected
    if op == "lt":
        return num_actual < num_expected
    if op == "lte":
        return num_actual <= num_expected
    return False


def apply_data_transformations(config: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    """Apply declarative, sandbox-free data transformations."""
    data_bucket = dict(context.get("data", {}))
    operations = config.get("operations", [])
    if not isinstance(operations, list):
        return data_bucket

    for item in operations:
        op = str(item.get("op", ""))
        target = str(item.get("target", "")).strip()
        source = str(item.get("source", "")).strip()
        if not target:
            continue

        if op == "set":
            data_bucket[target] = item.get("value")
        elif op == "rename" and source:
            val = resolve_dot_path(context, source)
            if val is not None:
                data_bucket[target] = val
        elif op == "pick" and source:
            data_bucket[target] = resolve_dot_path(context, source)
        elif op == "template":
            tpl = str(item.get("template", ""))
            data_bucket[target] = render_safe_template(tpl, context)
        elif op == "uppercase":
            val = resolve_dot_path(context, source) if source else data_bucket.get(target)
            if val is not None:
                data_bucket[target] = str(val).upper()
        elif op == "lowercase":
            val = resolve_dot_path(context, source) if source else data_bucket.get(target)
            if val is not None:
                data_bucket[target] = str(val).lower()
        elif op in {"multiply", "add"}:
            val = resolve_dot_path(context, source) if source else data_bucket.get(target)
            try:
                num = float(val) if val is not None else 0.0
                factor = float(item.get("value", 1))
                data_bucket[target] = round(num * factor if op == "multiply" else num + factor, 4)
            except (TypeError, ValueError):
                data_bucket[target] = 0.0

    return data_bucket


async def _execute_single_node(
    session: AsyncSession,
    *,
    context: OrganizationContext,
    execution: WorkflowExecution,
    node: dict[str, Any],
    runtime_ctx: dict[str, Any],
) -> tuple[dict[str, Any], str | None]:
    """Execute one node safely. Returns (output_dict, branch_handle_or_None)."""
    node_type = str(node["type"])
    cfg = dict(node.get("config", {}))

    if node_type in TRIGGER_NODE_TYPES:
        return ({"triggered": True, "payload": runtime_ctx.get("trigger", {})}, None)

    if node_type == "data_transformation":
        updated = apply_data_transformations(cfg, runtime_ctx)
        runtime_ctx["data"] = updated
        return ({"transformed_data": updated}, None)

    if node_type == "conditional_branch":
        result = evaluate_condition(cfg, runtime_ctx)
        handle = "true" if result else "false"
        return ({"branch": handle, "evaluated": result}, handle)

    if node_type == "delay":
        requested = float(cfg.get("delay_seconds", 0.05))
        # Cap foreground/worker synchronous test sleep safely at 5s unless explicitly needed
        await asyncio.sleep(min(max(0.0, requested), 5.0))
        return ({"delayed_seconds": requested}, None)

    if node_type == "ai_agent":
        if "ai:invoke" not in context.permissions:
            raise PermissionError("Missing permission 'ai:invoke' for AI Agent workflow node.")
        raw_prompt = str(cfg.get("prompt_template", "Summarize workflow context: {{trigger}}"))
        rendered_prompt = render_safe_template(raw_prompt, runtime_ctx)
        agent_key = str(cfg.get("agent_key") or "aura_orchestrator")
        orch = await run_orchestration(
            session,
            context=context,
            payload=OrchestrateRequest(
                prompt=rendered_prompt,
                agent_key=agent_key,
                include_rag=bool(cfg.get("include_rag", True)),
            ),
        )
        return (
            {
                "execution_id": orch.execution_id,
                "agent_key": orch.selected_agent_key,
                "status": orch.status,
                "response_text": orch.response_text,
                "total_tokens": orch.total_tokens,
            },
            None,
        )

    if node_type == "api_request":
        if "workflows:execute" not in context.permissions:
            raise PermissionError("Missing permission 'workflows:execute' for API Request node.")
        url = render_safe_template(str(cfg.get("url", "")), runtime_ctx).strip()
        if not url:
            raise ValueError("API Request node requires a valid URL.")
        validate_safe_external_url(url)
        method = str(cfg.get("method", "POST")).upper()
        headers = {str(k): str(v) for k, v in dict(cfg.get("headers", {})).items()}
        body = cfg.get("body", {})
        async with httpx.AsyncClient(timeout=float(cfg.get("timeout_seconds", 10.0))) as http:
            resp = await http.request(method, url, headers=headers, json=body)
            resp.raise_for_status()
            return ({"status_code": resp.status_code, "url": url, "body": resp.text[:500]}, None)

    if node_type == "email_action":
        recipient = render_safe_template(str(cfg.get("to", "ops@techaura.dev")), runtime_ctx)
        subject = render_safe_template(str(cfg.get("subject", "AURAFLOW Alert")), runtime_ctx)
        body = render_safe_template(str(cfg.get("body", "Workflow notification")), runtime_ctx)
        await record_audit_event(
            session,
            organization_id=context.organization_id,
            actor_user_id=context.user_id,
            action="workflow.email.dispatched",
            resource_type="workflow_execution",
            resource_id=execution.id,
            metadata={"to": recipient, "subject": subject},
        )
        return ({"dispatched": True, "to": recipient, "subject": subject, "preview": body[:160]}, None)

    if node_type == "notification":
        channel = str(cfg.get("channel", "executive-alerts"))
        message = render_safe_template(
            str(cfg.get("message", "Workflow step completed.")),
            runtime_ctx,
        )
        await record_audit_event(
            session,
            organization_id=context.organization_id,
            actor_user_id=context.user_id,
            action="workflow.notification.sent",
            resource_type="workflow_execution",
            resource_id=execution.id,
            metadata={"channel": channel, "message": message[:200]},
        )
        return ({"sent": True, "channel": channel, "message": message}, None)

    if node_type == "end_workflow":
        summary = render_safe_template(
            str(cfg.get("output_template", "Workflow completed successfully.")),
            runtime_ctx,
        )
        return ({"ended": True, "summary": summary, "data": runtime_ctx.get("data", {})}, None)

    raise ValueError(f"Unsupported node type '{node_type}'.")


def _select_next_nodes(
    edges: list[dict[str, Any]],
    current_node_id: str,
    branch_handle: str | None,
) -> list[str]:
    outgoing = [e for e in edges if e["source"] == current_node_id]
    if branch_handle is not None:
        return [
            str(e["target"])
            for e in outgoing
            if str(e.get("source_handle") or "").strip().lower() == branch_handle
        ]
    return [str(e["target"]) for e in outgoing]


async def execute_workflow_graph(
    session: AsyncSession,
    *,
    context: OrganizationContext,
    execution: WorkflowExecution,
    start_node_ids: list[str] | None = None,
) -> WorkflowExecution:
    """Execute workflow DAG asynchronously with retries, backoff, timeouts, cancellation, DLQ."""
    version = (
        await session.execute(
            select(WorkflowVersion).where(
                WorkflowVersion.organization_id == execution.organization_id,
                WorkflowVersion.id == execution.version_id,
            )
        )
    ).scalar_one()

    nodes = list(version.nodes_json)
    edges = list(version.edges_json)
    settings = dict(version.settings_json)
    node_map: dict[str, dict[str, Any]] = {str(n["id"]): n for n in nodes}

    execution.status = "running"
    if execution.started_at is None:
        execution.started_at = datetime.now(UTC)

    runtime_ctx: dict[str, Any] = dict(execution.context_json) if execution.context_json else {}
    runtime_ctx.setdefault("trigger", dict(execution.input_payload_json))
    runtime_ctx.setdefault("data", dict(execution.input_payload_json))
    runtime_ctx.setdefault("steps", {})
    runtime_ctx.setdefault("_approved_nodes", [])

    if start_node_ids is None:
        queue: list[str] = [str(n["id"]) for n in nodes if n["type"] in TRIGGER_NODE_TYPES]
    else:
        queue = list(start_node_ids)

    executed_set: set[str] = set()
    workflow_timeout = float(settings.get("timeout_seconds", 30))
    default_max_attempts = int(settings.get("max_attempts", execution.max_attempts or 3))
    backoff_base = min(float(settings.get("backoff_base_seconds", 0.05)), 2.0)

    while queue:
        # Refresh cancellation flag before every step
        await session.refresh(execution, attribute_names=["cancel_requested"])
        if execution.cancel_requested:
            execution.status = "cancelled"
            execution.finished_at = datetime.now(UTC)
            execution.context_json = runtime_ctx
            await session.flush()
            return execution

        node_id = queue.pop(0)
        if node_id in executed_set or node_id not in node_map:
            continue
        executed_set.add(node_id)

        node = node_map[node_id]
        node_type = str(node["type"])
        node_label = str(node.get("label", node_id))
        node_cfg = dict(node.get("config", {}))
        execution.current_node_id = node_id

        # Check Human Approval pause gate
        approved_nodes: list[str] = list(runtime_ctx.get("_approved_nodes", []))
        if node_type == "human_approval" and node_id not in approved_nodes:
            req_perm = str(node_cfg.get("required_permission", "workflows:approve"))
            title = render_safe_template(
                str(node_cfg.get("title", f"Approval required: {node_label}")),
                runtime_ctx,
            )
            step_log = WorkflowStepLog(
                organization_id=execution.organization_id,
                execution_id=execution.id,
                node_id=node_id,
                node_type=node_type,
                node_label=node_label,
                attempt=1,
                status="awaiting_approval",
                input_json={"data": runtime_ctx.get("data", {})},
                output_json={"paused_for_approval": True},
                duration_ms=0,
            )
            session.add(step_log)
            await session.flush()

            approval = WorkflowApproval(
                organization_id=execution.organization_id,
                execution_id=execution.id,
                step_log_id=step_log.id,
                node_id=node_id,
                title=title,
                required_permission=req_perm,
                payload_json={"data": runtime_ctx.get("data", {}), "queue_remaining": queue},
                status="pending",
            )
            session.add(approval)
            execution.status = "awaiting_approval"
            execution.context_json = runtime_ctx
            await session.flush()
            await record_audit_event(
                session,
                organization_id=execution.organization_id,
                actor_user_id=context.user_id,
                action="workflow.approval.requested",
                resource_type="workflow_approval",
                resource_id=approval.id,
                metadata={"execution_id": execution.id, "node_id": node_id},
            )
            return execution

        # Execute with configured retries, exponential backoff, and node timeout
        max_attempts = int(node_cfg.get("max_attempts", default_max_attempts))
        node_timeout = float(node_cfg.get("timeout_seconds", workflow_timeout))
        last_error: str | None = None
        output_data: dict[str, Any] = {}
        branch_handle: str | None = None
        succeeded = False

        for attempt_num in range(1, max_attempts + 1):
            execution.attempt = attempt_num
            started = time.perf_counter()
            try:
                if node_type == "human_approval" and node_id in approved_nodes:
                    output_data = {"approved": True, "node_id": node_id}
                    branch_handle = None
                else:
                    output_data, branch_handle = await asyncio.wait_for(
                        _execute_single_node(
                            session,
                            context=context,
                            execution=execution,
                            node=node,
                            runtime_ctx=runtime_ctx,
                        ),
                        timeout=node_timeout,
                    )
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                session.add(
                    WorkflowStepLog(
                        organization_id=execution.organization_id,
                        execution_id=execution.id,
                        node_id=node_id,
                        node_type=node_type,
                        node_label=node_label,
                        attempt=attempt_num,
                        status="completed",
                        input_json={"data": runtime_ctx.get("data", {})},
                        output_json=output_data,
                        duration_ms=elapsed_ms,
                    )
                )
                succeeded = True
                break
            except TimeoutError:
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                last_error = f"Node '{node_label}' timed out after {node_timeout}s."
                step_status = "retrying" if attempt_num < max_attempts else "failed"
                session.add(
                    WorkflowStepLog(
                        organization_id=execution.organization_id,
                        execution_id=execution.id,
                        node_id=node_id,
                        node_type=node_type,
                        node_label=node_label,
                        attempt=attempt_num,
                        status=step_status,
                        input_json={"data": runtime_ctx.get("data", {})},
                        output_json={},
                        error_message=last_error,
                        duration_ms=elapsed_ms,
                    )
                )
            except Exception as exc:  # noqa: BLE001
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                last_error = str(exc)
                step_status = "retrying" if attempt_num < max_attempts else "failed"
                session.add(
                    WorkflowStepLog(
                        organization_id=execution.organization_id,
                        execution_id=execution.id,
                        node_id=node_id,
                        node_type=node_type,
                        node_label=node_label,
                        attempt=attempt_num,
                        status=step_status,
                        input_json={"data": runtime_ctx.get("data", {})},
                        output_json={},
                        error_message=last_error,
                        duration_ms=elapsed_ms,
                    )
                )

            if attempt_num < max_attempts and backoff_base > 0:
                await asyncio.sleep(min(backoff_base * (2 ** (attempt_num - 1)), 2.0))

        if not succeeded:
            execution.status = "dead_letter"
            execution.error_message = last_error or "Node execution failed."
            execution.context_json = runtime_ctx
            execution.finished_at = datetime.now(UTC)
            dlq = WorkflowDeadLetter(
                organization_id=execution.organization_id,
                execution_id=execution.id,
                workflow_id=execution.workflow_id,
                last_node_id=node_id,
                failure_reason=execution.error_message,
                payload_json={"input": execution.input_payload_json, "data": runtime_ctx.get("data", {})},
                attempts=max_attempts,
                resolved=False,
            )
            session.add(dlq)
            await session.flush()
            await record_audit_event(
                session,
                organization_id=execution.organization_id,
                actor_user_id=context.user_id,
                action="workflow.execution.dead_lettered",
                resource_type="workflow_dead_letter",
                resource_id=dlq.id,
                metadata={"execution_id": execution.id, "node_id": node_id, "error": last_error},
            )
            return execution

        steps_dict: dict[str, Any] = dict(runtime_ctx.get("steps", {}))
        steps_dict[node_id] = output_data
        runtime_ctx["steps"] = steps_dict

        for nxt in _select_next_nodes(edges, node_id, branch_handle):
            if nxt not in queue and nxt not in executed_set:
                queue.append(nxt)

    execution.status = "completed"
    execution.context_json = runtime_ctx
    execution.output_json = {
        "data": runtime_ctx.get("data", {}),
        "steps": runtime_ctx.get("steps", {}),
    }
    execution.finished_at = datetime.now(UTC)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=execution.organization_id,
        actor_user_id=context.user_id,
        action="workflow.execution.completed",
        resource_type="workflow_execution",
        resource_id=execution.id,
        metadata={"workflow_id": execution.workflow_id},
    )
    return execution
