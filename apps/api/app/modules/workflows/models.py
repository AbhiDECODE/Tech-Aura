from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.models import Base, JSONVariant, TimestampMixin, utc_now


class WorkflowDefinition(TimestampMixin, Base):
    __tablename__ = "workflows"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_workflows_org_id"),
        UniqueConstraint("organization_id", "slug", name="uq_workflows_org_slug"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    trigger_type: Mapped[str] = mapped_column(String(48), default="manual_trigger", nullable=False)
    schedule_cron: Mapped[str | None] = mapped_column(String(64), nullable=True)
    db_event_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    webhook_token_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    latest_version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    active_version_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    last_scheduled_run_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    created_by_user_id: Mapped[str] = mapped_column(String(36), nullable=False)


class WorkflowVersion(Base):
    __tablename__ = "workflow_versions"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_wf_versions_org_id"),
        UniqueConstraint(
            "organization_id",
            "workflow_id",
            "version_number",
            name="uq_wf_versions_org_wf_ver",
        ),
        ForeignKeyConstraint(
            ["organization_id", "workflow_id"],
            ["workflows.organization_id", "workflows.id"],
            ondelete="CASCADE",
            name="fk_wf_versions_org_wf",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    workflow_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    nodes_json: Mapped[list[dict[str, object]]] = mapped_column(
        JSONVariant,
        default=list,
        nullable=False,
    )
    edges_json: Mapped[list[dict[str, object]]] = mapped_column(
        JSONVariant,
        default=list,
        nullable=False,
    )
    settings_json: Mapped[dict[str, object]] = mapped_column(
        JSONVariant,
        default=dict,
        nullable=False,
    )
    created_by_user_id: Mapped[str] = mapped_column(String(36), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )


class WorkflowUsageQuota(TimestampMixin, Base):
    __tablename__ = "workflow_usage_quotas"
    __table_args__ = (
        UniqueConstraint("organization_id", "period_ym", name="uq_wf_quota_org_period"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    period_ym: Mapped[str] = mapped_column(String(7), nullable=False)  # YYYY-MM
    max_workflows: Mapped[int] = mapped_column(Integer, default=50, nullable=False)
    max_monthly_executions: Mapped[int] = mapped_column(Integer, default=2000, nullable=False)
    executions_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class WorkflowExecution(TimestampMixin, Base):
    __tablename__ = "workflow_executions"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_wf_exec_org_id"),
        UniqueConstraint(
            "organization_id",
            "idempotency_key",
            name="uq_wf_exec_org_idempotency",
        ),
        ForeignKeyConstraint(
            ["organization_id", "workflow_id"],
            ["workflows.organization_id", "workflows.id"],
            ondelete="CASCADE",
            name="fk_wf_exec_org_wf",
        ),
        ForeignKeyConstraint(
            ["organization_id", "version_id"],
            ["workflow_versions.organization_id", "workflow_versions.id"],
            ondelete="CASCADE",
            name="fk_wf_exec_org_ver",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    workflow_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    version_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    triggered_by_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    trigger_type: Mapped[str] = mapped_column(String(48), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(120), nullable=False)
    job_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(
        String(32),
        default="queued",
        nullable=False,
    )  # queued|running|awaiting_approval|completed|failed|dead_letter|cancelled|timed_out
    current_node_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    cancel_requested: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    attempt: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    input_payload_json: Mapped[dict[str, object]] = mapped_column(
        JSONVariant,
        default=dict,
        nullable=False,
    )
    context_json: Mapped[dict[str, object]] = mapped_column(
        JSONVariant,
        default=dict,
        nullable=False,
    )
    output_json: Mapped[dict[str, object]] = mapped_column(
        JSONVariant,
        default=dict,
        nullable=False,
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class WorkflowStepLog(Base):
    __tablename__ = "workflow_step_logs"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_wf_steps_org_id"),
        ForeignKeyConstraint(
            ["organization_id", "execution_id"],
            ["workflow_executions.organization_id", "workflow_executions.id"],
            ondelete="CASCADE",
            name="fk_wf_steps_org_exec",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    execution_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    node_id: Mapped[str] = mapped_column(String(80), nullable=False)
    node_type: Mapped[str] = mapped_column(String(48), nullable=False)
    node_label: Mapped[str] = mapped_column(String(160), nullable=False)
    attempt: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    input_json: Mapped[dict[str, object]] = mapped_column(JSONVariant, default=dict, nullable=False)
    output_json: Mapped[dict[str, object]] = mapped_column(JSONVariant, default=dict, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )


class WorkflowApproval(TimestampMixin, Base):
    __tablename__ = "workflow_approvals"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "execution_id"],
            ["workflow_executions.organization_id", "workflow_executions.id"],
            ondelete="CASCADE",
            name="fk_wf_approvals_org_exec",
        ),
        ForeignKeyConstraint(
            ["organization_id", "step_log_id"],
            ["workflow_step_logs.organization_id", "workflow_step_logs.id"],
            ondelete="CASCADE",
            name="fk_wf_approvals_org_step",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    execution_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    step_log_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    node_id: Mapped[str] = mapped_column(String(80), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    required_permission: Mapped[str] = mapped_column(
        String(80),
        default="workflows:approve",
        nullable=False,
    )
    payload_json: Mapped[dict[str, object]] = mapped_column(JSONVariant, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="pending", nullable=False)
    decided_by_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    decision_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class WorkflowDeadLetter(TimestampMixin, Base):
    __tablename__ = "workflow_dead_letters"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "execution_id"],
            ["workflow_executions.organization_id", "workflow_executions.id"],
            ondelete="CASCADE",
            name="fk_wf_dlq_org_exec",
        ),
        ForeignKeyConstraint(
            ["organization_id", "workflow_id"],
            ["workflows.organization_id", "workflows.id"],
            ondelete="CASCADE",
            name="fk_wf_dlq_org_wf",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    execution_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    workflow_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    last_node_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    failure_reason: Mapped[str] = mapped_column(Text, nullable=False)
    payload_json: Mapped[dict[str, object]] = mapped_column(JSONVariant, default=dict, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
