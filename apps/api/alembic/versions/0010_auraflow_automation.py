"""Create AURAFLOW automation platform tables with strict tenant RLS policies.

Revision ID: 0010_auraflow_automation
Revises: 0009_ai_agent_platform
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0010_auraflow_automation"
down_revision: str | None = "0009_ai_agent_platform"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

WORKFLOW_TABLES = (
    "workflows",
    "workflow_versions",
    "workflow_usage_quotas",
    "workflow_executions",
    "workflow_step_logs",
    "workflow_approvals",
    "workflow_dead_letters",
)


def upgrade() -> None:
    op.create_table(
        "workflows",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("slug", sa.String(length=80), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column(
            "trigger_type",
            sa.String(length=48),
            nullable=False,
            server_default="manual_trigger",
        ),
        sa.Column("schedule_cron", sa.String(length=64), nullable=True),
        sa.Column("db_event_name", sa.String(length=80), nullable=True),
        sa.Column("webhook_token_hash", sa.String(length=128), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("latest_version_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("active_version_id", sa.String(length=36), nullable=True),
        sa.Column("last_scheduled_run_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by_user_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_workflows_org_id"),
        sa.UniqueConstraint("organization_id", "slug", name="uq_workflows_org_slug"),
    )
    op.create_index("ix_workflows_organization_id", "workflows", ["organization_id"])

    op.create_table(
        "workflow_versions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("workflow_id", sa.String(length=36), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column(
            "nodes_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="[]",
        ),
        sa.Column(
            "edges_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="[]",
        ),
        sa.Column(
            "settings_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column("created_by_user_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_wf_versions_org_id"),
        sa.UniqueConstraint(
            "organization_id",
            "workflow_id",
            "version_number",
            name="uq_wf_versions_org_wf_ver",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "workflow_id"],
            ["workflows.organization_id", "workflows.id"],
            ondelete="CASCADE",
            name="fk_wf_versions_org_wf",
        ),
    )
    op.create_index("ix_workflow_versions_organization_id", "workflow_versions", ["organization_id"])
    op.create_index("ix_workflow_versions_workflow_id", "workflow_versions", ["workflow_id"])

    op.create_table(
        "workflow_usage_quotas",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("period_ym", sa.String(length=7), nullable=False),
        sa.Column("max_workflows", sa.Integer(), nullable=False, server_default="50"),
        sa.Column("max_monthly_executions", sa.Integer(), nullable=False, server_default="2000"),
        sa.Column("executions_used", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "period_ym", name="uq_wf_quota_org_period"),
    )
    op.create_index(
        "ix_workflow_usage_quotas_organization_id",
        "workflow_usage_quotas",
        ["organization_id"],
    )

    op.create_table(
        "workflow_executions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("workflow_id", sa.String(length=36), nullable=False),
        sa.Column("version_id", sa.String(length=36), nullable=False),
        sa.Column("triggered_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("trigger_type", sa.String(length=48), nullable=False),
        sa.Column("idempotency_key", sa.String(length=120), nullable=False),
        sa.Column("job_id", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="queued"),
        sa.Column("current_node_id", sa.String(length=80), nullable=True),
        sa.Column("cancel_requested", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("attempt", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="3"),
        sa.Column(
            "input_payload_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column(
            "context_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column(
            "output_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_wf_exec_org_id"),
        sa.UniqueConstraint(
            "organization_id",
            "idempotency_key",
            name="uq_wf_exec_org_idempotency",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "workflow_id"],
            ["workflows.organization_id", "workflows.id"],
            ondelete="CASCADE",
            name="fk_wf_exec_org_wf",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "version_id"],
            ["workflow_versions.organization_id", "workflow_versions.id"],
            ondelete="CASCADE",
            name="fk_wf_exec_org_ver",
        ),
    )
    op.create_index(
        "ix_workflow_executions_organization_id",
        "workflow_executions",
        ["organization_id"],
    )
    op.create_index("ix_workflow_executions_workflow_id", "workflow_executions", ["workflow_id"])
    op.create_index("ix_workflow_executions_version_id", "workflow_executions", ["version_id"])

    op.create_table(
        "workflow_step_logs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("execution_id", sa.String(length=36), nullable=False),
        sa.Column("node_id", sa.String(length=80), nullable=False),
        sa.Column("node_type", sa.String(length=48), nullable=False),
        sa.Column("node_label", sa.String(length=160), nullable=False),
        sa.Column("attempt", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column(
            "input_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column(
            "output_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_wf_steps_org_id"),
        sa.ForeignKeyConstraint(
            ["organization_id", "execution_id"],
            ["workflow_executions.organization_id", "workflow_executions.id"],
            ondelete="CASCADE",
            name="fk_wf_steps_org_exec",
        ),
    )
    op.create_index(
        "ix_workflow_step_logs_organization_id",
        "workflow_step_logs",
        ["organization_id"],
    )
    op.create_index("ix_workflow_step_logs_execution_id", "workflow_step_logs", ["execution_id"])

    op.create_table(
        "workflow_approvals",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("execution_id", sa.String(length=36), nullable=False),
        sa.Column("step_log_id", sa.String(length=36), nullable=False),
        sa.Column("node_id", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column(
            "required_permission",
            sa.String(length=80),
            nullable=False,
            server_default="workflows:approve",
        ),
        sa.Column(
            "payload_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="pending"),
        sa.Column("decided_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("decision_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "execution_id"],
            ["workflow_executions.organization_id", "workflow_executions.id"],
            ondelete="CASCADE",
            name="fk_wf_approvals_org_exec",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "step_log_id"],
            ["workflow_step_logs.organization_id", "workflow_step_logs.id"],
            ondelete="CASCADE",
            name="fk_wf_approvals_org_step",
        ),
    )
    op.create_index(
        "ix_workflow_approvals_organization_id",
        "workflow_approvals",
        ["organization_id"],
    )
    op.create_index("ix_workflow_approvals_execution_id", "workflow_approvals", ["execution_id"])
    op.create_index("ix_workflow_approvals_step_log_id", "workflow_approvals", ["step_log_id"])

    op.create_table(
        "workflow_dead_letters",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("execution_id", sa.String(length=36), nullable=False),
        sa.Column("workflow_id", sa.String(length=36), nullable=False),
        sa.Column("last_node_id", sa.String(length=80), nullable=True),
        sa.Column("failure_reason", sa.Text(), nullable=False),
        sa.Column(
            "payload_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("resolved", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "execution_id"],
            ["workflow_executions.organization_id", "workflow_executions.id"],
            ondelete="CASCADE",
            name="fk_wf_dlq_org_exec",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "workflow_id"],
            ["workflows.organization_id", "workflows.id"],
            ondelete="CASCADE",
            name="fk_wf_dlq_org_wf",
        ),
    )
    op.create_index(
        "ix_workflow_dead_letters_organization_id",
        "workflow_dead_letters",
        ["organization_id"],
    )
    op.create_index(
        "ix_workflow_dead_letters_execution_id",
        "workflow_dead_letters",
        ["execution_id"],
    )
    op.create_index(
        "ix_workflow_dead_letters_workflow_id",
        "workflow_dead_letters",
        ["workflow_id"],
    )

    for table_name in WORKFLOW_TABLES:
        op.execute(f"ALTER TABLE {table_name} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {table_name} FORCE ROW LEVEL SECURITY;")
        op.execute(
            f"""
            CREATE POLICY {table_name}_org_isolation ON {table_name}
            USING (
                organization_id = NULLIF(current_setting('app.current_organization_id', true), '')
            )
            WITH CHECK (
                organization_id = NULLIF(current_setting('app.current_organization_id', true), '')
            );
            """
        )


def downgrade() -> None:
    for table_name in reversed(WORKFLOW_TABLES):
        op.execute(f"DROP POLICY IF EXISTS {table_name}_org_isolation ON {table_name};")
        op.drop_table(table_name)
