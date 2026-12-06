from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

NodeTypeLiteral = Literal[
    "manual_trigger",
    "schedule_trigger",
    "webhook_trigger",
    "database_event_trigger",
    "conditional_branch",
    "ai_agent",
    "api_request",
    "email_action",
    "notification",
    "delay",
    "human_approval",
    "data_transformation",
    "end_workflow",
]


class WorkflowNodeInput(BaseModel):
    id: str = Field(min_length=1, max_length=80)
    type: NodeTypeLiteral
    label: str = Field(min_length=1, max_length=160)
    position: dict[str, float] = Field(default_factory=lambda: {"x": 100.0, "y": 100.0})
    config: dict[str, Any] = Field(default_factory=dict)


class WorkflowEdgeInput(BaseModel):
    id: str = Field(min_length=1, max_length=120)
    source: str = Field(min_length=1, max_length=80)
    target: str = Field(min_length=1, max_length=80)
    source_handle: str | None = Field(default=None, max_length=32)
    label: str | None = Field(default=None, max_length=64)


class WorkflowSettingsInput(BaseModel):
    max_attempts: int = Field(default=3, ge=1, le=5)
    backoff_base_seconds: float = Field(default=1.0, ge=0.0, le=30.0)
    timeout_seconds: int = Field(default=30, ge=2, le=300)
    require_approval_for_external: bool = False


class WorkflowCreateInput(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    slug: str = Field(min_length=2, max_length=80, pattern="^[a-z0-9-]+$")
    description: str = Field(default="", max_length=1000)
    is_active: bool = True
    nodes: list[WorkflowNodeInput] = Field(min_length=2, max_length=60)
    edges: list[WorkflowEdgeInput] = Field(default_factory=list, max_length=120)
    settings: WorkflowSettingsInput = Field(default_factory=WorkflowSettingsInput)


class WorkflowSaveVersionInput(BaseModel):
    description: str | None = Field(default=None, max_length=1000)
    is_active: bool | None = None
    nodes: list[WorkflowNodeInput] = Field(min_length=2, max_length=60)
    edges: list[WorkflowEdgeInput] = Field(default_factory=list, max_length=120)
    settings: WorkflowSettingsInput = Field(default_factory=WorkflowSettingsInput)


class WorkflowVersionOut(BaseModel):
    id: str
    workflow_id: str
    version_number: int
    nodes: list[dict[str, Any]]
    edges: list[dict[str, Any]]
    settings: dict[str, Any]
    created_by_user_id: str
    created_at: datetime


class WorkflowOut(BaseModel):
    id: str
    organization_id: str
    name: str
    slug: str
    description: str
    trigger_type: str
    schedule_cron: str | None
    db_event_name: str | None
    is_active: bool
    latest_version_number: int
    active_version_id: str | None
    active_version: WorkflowVersionOut | None = None
    webhook_token: str | None = None
    created_at: datetime
    updated_at: datetime


class TriggerWorkflowInput(BaseModel):
    idempotency_key: str | None = Field(default=None, min_length=4, max_length=120)
    payload: dict[str, Any] = Field(default_factory=dict)
    run_async: bool = False


class StepLogOut(BaseModel):
    id: str
    node_id: str
    node_type: str
    node_label: str
    attempt: int
    status: str
    input: dict[str, Any]
    output: dict[str, Any]
    error_message: str | None
    duration_ms: int
    created_at: datetime


class WorkflowApprovalOut(BaseModel):
    id: str
    organization_id: str
    execution_id: str
    step_log_id: str
    node_id: str
    title: str
    required_permission: str
    payload: dict[str, Any]
    status: str
    decided_by_user_id: str | None
    decision_note: str
    decided_at: datetime | None
    created_at: datetime


class WorkflowApprovalDecisionInput(BaseModel):
    decision: Literal["approved", "rejected"]
    note: str = Field(default="", max_length=500)


class WorkflowExecutionOut(BaseModel):
    id: str
    organization_id: str
    workflow_id: str
    version_id: str
    trigger_type: str
    idempotency_key: str
    job_id: str | None
    status: str
    current_node_id: str | None
    cancel_requested: bool
    attempt: int
    max_attempts: int
    input_payload: dict[str, Any]
    context: dict[str, Any]
    output: dict[str, Any]
    error_message: str | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime
    step_logs: list[StepLogOut] = Field(default_factory=list)


class DeadLetterOut(BaseModel):
    id: str
    organization_id: str
    execution_id: str
    workflow_id: str
    last_node_id: str | None
    failure_reason: str
    payload: dict[str, Any]
    attempts: int
    resolved: bool
    created_at: datetime


class UsageQuotaOut(BaseModel):
    organization_id: str
    period_ym: str
    max_workflows: int
    max_monthly_executions: int
    executions_used: int
    workflows_count: int


class UsageQuotaUpdateInput(BaseModel):
    max_workflows: int = Field(ge=1, le=500)
    max_monthly_executions: int = Field(ge=1, le=500000)


class DbEventEmitInput(BaseModel):
    event_name: str = Field(min_length=3, max_length=80)
    payload: dict[str, Any] = Field(default_factory=dict)
    idempotency_key: str | None = Field(default=None, min_length=4, max_length=120)
