from __future__ import annotations

import ipaddress
from collections import defaultdict, deque
from urllib.parse import urlparse

from app.core.exceptions import DomainValidationError
from app.modules.workflows.schemas import WorkflowEdgeInput, WorkflowNodeInput

TRIGGER_NODE_TYPES: frozenset[str] = frozenset(
    {
        "manual_trigger",
        "schedule_trigger",
        "webhook_trigger",
        "database_event_trigger",
    }
)

ALL_NODE_TYPES: frozenset[str] = TRIGGER_NODE_TYPES | frozenset(
    {
        "conditional_branch",
        "ai_agent",
        "api_request",
        "email_action",
        "notification",
        "delay",
        "human_approval",
        "data_transformation",
        "end_workflow",
    }
)

ALLOWED_BRANCH_OPERATORS: frozenset[str] = frozenset(
    {"eq", "neq", "gt", "gte", "lt", "lte", "contains", "in", "exists"}
)

ALLOWED_TRANSFORM_OPS: frozenset[str] = frozenset(
    {"set", "rename", "pick", "template", "uppercase", "lowercase", "multiply", "add"}
)

FORBIDDEN_CONFIG_KEYS: frozenset[str] = frozenset(
    {"code", "script", "eval", "exec", "python", "shell", "command", "subprocess"}
)


def validate_safe_external_url(url: str) -> None:
    """Reject non-HTTP(S) and internal/SSRF target URLs on API Request nodes."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"https", "http"} or not parsed.hostname:
        raise DomainValidationError("API Request URL must use http(s) with a valid hostname.")

    host = parsed.hostname.lower()
    if host in {"localhost", "metadata.google.internal"} or host.endswith(".local"):
        raise DomainValidationError("API Request cannot target loopback or local hosts.")

    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise DomainValidationError("API Request cannot target private or link-local IP ranges.")
    except ValueError:
        pass


def validate_cron_expression(cron: str) -> None:
    parts = [p for p in cron.strip().split() if p]
    if len(parts) != 5:
        raise DomainValidationError(
            "Schedule trigger cron expression must have exactly 5 fields (e.g. '*/5 * * * *')."
        )


def validate_workflow_graph(
    nodes: list[WorkflowNodeInput],
    edges: list[WorkflowEdgeInput],
) -> tuple[str, str | None, str | None]:
    """Validate workflow DAG structure, node configs, and connection constraints."""
    if not nodes:
        raise DomainValidationError("Workflow must contain at least one trigger node.")

    node_map: dict[str, WorkflowNodeInput] = {}
    trigger_nodes: list[WorkflowNodeInput] = []

    for node in nodes:
        if node.id in node_map:
            raise DomainValidationError(f"Duplicate node id '{node.id}'.")
        if node.type not in ALL_NODE_TYPES:
            raise DomainValidationError(f"Unsupported node type '{node.type}'.")

        lower_keys = {k.lower() for k in node.config}
        forbidden_found = lower_keys & FORBIDDEN_CONFIG_KEYS
        if forbidden_found:
            raise DomainValidationError(
                f"Unsafe arbitrary code keys forbidden in node '{node.id}': "
                f"{sorted(forbidden_found)}."
            )

        _validate_node_config(node)
        node_map[node.id] = node
        if node.type in TRIGGER_NODE_TYPES:
            trigger_nodes.append(node)

    if len(trigger_nodes) != 1:
        raise DomainValidationError(
            "Workflow must contain exactly one entry Trigger node (Manual, Schedule, Webhook, or Database Event)."
        )

    in_degree: dict[str, int] = {nid: 0 for nid in node_map}
    adj: dict[str, list[str]] = defaultdict(list)

    for edge in edges:
        if edge.source not in node_map or edge.target not in node_map:
            raise DomainValidationError(
                f"Edge '{edge.id}' references nonexistent source or target node."
            )
        if edge.source == edge.target:
            raise DomainValidationError(f"Self-loop detected on node '{edge.source}'.")

        src_node = node_map[edge.source]
        dst_node = node_map[edge.target]

        if dst_node.type in TRIGGER_NODE_TYPES:
            raise DomainValidationError(
                f"Trigger node '{dst_node.label}' cannot accept incoming connections."
            )
        if src_node.type == "end_workflow":
            raise DomainValidationError(
                f"End Workflow node '{src_node.label}' cannot have outgoing connections."
            )
        if src_node.type == "conditional_branch":
            handle = (edge.source_handle or "").strip().lower()
            if handle not in {"true", "false"}:
                raise DomainValidationError(
                    f"Conditional Branch '{src_node.label}' connections must specify "
                    "'true' or 'false' source_handle."
                )

        adj[edge.source].append(edge.target)
        in_degree[edge.target] += 1

    # Kahn topological sort to ensure acyclic DAG
    queue: deque[str] = deque(nid for nid, deg in in_degree.items() if deg == 0)
    visited = 0
    while queue:
        curr = queue.popleft()
        visited += 1
        for nxt in adj[curr]:
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                queue.append(nxt)

    if visited != len(node_map):
        raise DomainValidationError("Workflow graph contains a cycle; loops are not permitted.")

    primary_trigger = trigger_nodes[0]
    cron = (
        str(primary_trigger.config.get("cron", "")).strip() or None
        if primary_trigger.type == "schedule_trigger"
        else None
    )
    db_event = (
        str(primary_trigger.config.get("event_name", "")).strip() or None
        if primary_trigger.type == "database_event_trigger"
        else None
    )
    return (primary_trigger.type, cron, db_event)


def _validate_node_config(node: WorkflowNodeInput) -> None:
    cfg = node.config
    if node.type == "schedule_trigger":
        cron = str(cfg.get("cron", "*/15 * * * *"))
        validate_cron_expression(cron)
    elif node.type == "database_event_trigger":
        event_name = str(cfg.get("event_name", "")).strip()
        if not event_name:
            raise DomainValidationError("Database Event Trigger requires 'event_name'.")
    elif node.type == "conditional_branch":
        op = str(cfg.get("operator", "eq"))
        if op not in ALLOWED_BRANCH_OPERATORS:
            raise DomainValidationError(f"Unsupported conditional operator '{op}'.")
        if not str(cfg.get("field", "")).strip():
            raise DomainValidationError("Conditional Branch requires a target 'field' path.")
    elif node.type == "api_request":
        url = str(cfg.get("url", "")).strip()
        if url:
            validate_safe_external_url(url)
    elif node.type == "delay":
        delay_seconds = float(cfg.get("delay_seconds", 1))
        if delay_seconds < 0 or delay_seconds > 86400:
            raise DomainValidationError("Delay seconds must be between 0 and 86400.")
    elif node.type == "data_transformation":
        ops = cfg.get("operations", [])
        if not isinstance(ops, list):
            raise DomainValidationError("Data Transformation 'operations' must be a list.")
        for item in ops:
            if not isinstance(item, dict) or item.get("op") not in ALLOWED_TRANSFORM_OPS:
                raise DomainValidationError(
                    "Data Transformation only supports safe declarative ops: "
                    f"{sorted(ALLOWED_TRANSFORM_OPS)}."
                )
