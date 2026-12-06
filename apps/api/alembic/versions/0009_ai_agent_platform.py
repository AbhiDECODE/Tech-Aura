"""Create multi-agent AI platform tables with strict tenant RLS policies.

Revision ID: 0009_ai_agent_platform
Revises: 0008_analytics_module
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0009_ai_agent_platform"
down_revision: str | None = "0008_analytics_module"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

AI_TABLES = (
    "ai_agent_configs",
    "ai_conversations",
    "ai_messages",
    "ai_knowledge_bases",
    "ai_document_chunks",
    "ai_executions",
    "ai_tool_executions",
    "ai_approval_requests",
)


def upgrade() -> None:
    op.create_table(
        "ai_agent_configs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("agent_key", sa.String(length=64), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("provider", sa.String(length=32), nullable=False, server_default="mock"),
        sa.Column("model", sa.String(length=120), nullable=False, server_default="techaura-mock-1"),
        sa.Column("temperature", sa.Float(), nullable=False, server_default="0.2"),
        sa.Column("max_tokens", sa.Integer(), nullable=False, server_default="1200"),
        sa.Column("timeout_seconds", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("max_retries", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("system_prompt", sa.Text(), nullable=False),
        sa.Column(
            "allowed_tools_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="[]",
        ),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "agent_key", name="uq_ai_agent_configs_org_key"),
    )
    op.create_index("ix_ai_agent_configs_organization_id", "ai_agent_configs", ["organization_id"])

    op.create_table(
        "ai_conversations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "agent_key",
            sa.String(length=64),
            nullable=False,
            server_default="aura_orchestrator",
        ),
        sa.Column(
            "title",
            sa.String(length=200),
            nullable=False,
            server_default="Executive AI Session",
        ),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="active"),
        sa.Column("context_summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_ai_conversations_org_id"),
    )
    op.create_index("ix_ai_conversations_organization_id", "ai_conversations", ["organization_id"])
    op.create_index("ix_ai_conversations_user_id", "ai_conversations", ["user_id"])

    op.create_table(
        "ai_messages",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("conversation_id", sa.String(length=36), nullable=False),
        sa.Column("role", sa.String(length=24), nullable=False),
        sa.Column(
            "agent_key",
            sa.String(length=64),
            nullable=False,
            server_default="aura_orchestrator",
        ),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "metadata_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "conversation_id"],
            ["ai_conversations.organization_id", "ai_conversations.id"],
            ondelete="CASCADE",
            name="fk_ai_messages_org_conversation",
        ),
    )
    op.create_index("ix_ai_messages_organization_id", "ai_messages", ["organization_id"])
    op.create_index("ix_ai_messages_conversation_id", "ai_messages", ["conversation_id"])

    op.create_table(
        "ai_knowledge_bases",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("slug", sa.String(length=80), nullable=False),
        sa.Column("department_scope", sa.String(length=64), nullable=False, server_default="company"),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_ai_kb_org_id"),
        sa.UniqueConstraint("organization_id", "slug", name="uq_ai_kb_org_slug"),
    )
    op.create_index(
        "ix_ai_knowledge_bases_organization_id",
        "ai_knowledge_bases",
        ["organization_id"],
    )

    op.create_table(
        "ai_document_chunks",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("knowledge_base_id", sa.String(length=36), nullable=False),
        sa.Column("source_title", sa.String(length=200), nullable=False),
        sa.Column("source_type", sa.String(length=48), nullable=False, server_default="document"),
        sa.Column("chunk_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "embedding_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="[]",
        ),
        sa.Column("token_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("injection_flagged", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "metadata_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "knowledge_base_id"],
            ["ai_knowledge_bases.organization_id", "ai_knowledge_bases.id"],
            ondelete="CASCADE",
            name="fk_ai_chunks_org_kb",
        ),
    )
    op.create_index(
        "ix_ai_document_chunks_organization_id",
        "ai_document_chunks",
        ["organization_id"],
    )
    op.create_index(
        "ix_ai_document_chunks_knowledge_base_id",
        "ai_document_chunks",
        ["knowledge_base_id"],
    )

    op.create_table(
        "ai_executions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("conversation_id", sa.String(length=36), nullable=False),
        sa.Column(
            "actor_user_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("intent", sa.String(length=80), nullable=False),
        sa.Column("selected_agent_key", sa.String(length=64), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False, server_default="mock"),
        sa.Column("model", sa.String(length=120), nullable=False, server_default="techaura-mock-1"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="completed"),
        sa.Column(
            "plan_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column(
            "retrieved_chunk_ids_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="[]",
        ),
        sa.Column("response_text", sa.Text(), nullable=False, server_default=""),
        sa.Column(
            "structured_output_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column("input_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("output_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("estimated_cost_usd", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("latency_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("error_code", sa.String(length=80), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_ai_executions_org_id"),
        sa.ForeignKeyConstraint(
            ["organization_id", "conversation_id"],
            ["ai_conversations.organization_id", "ai_conversations.id"],
            ondelete="CASCADE",
            name="fk_ai_executions_org_conv",
        ),
    )
    op.create_index("ix_ai_executions_organization_id", "ai_executions", ["organization_id"])
    op.create_index("ix_ai_executions_conversation_id", "ai_executions", ["conversation_id"])
    op.create_index(
        "ix_ai_executions_selected_agent_key",
        "ai_executions",
        ["selected_agent_key"],
    )

    op.create_table(
        "ai_tool_executions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("execution_id", sa.String(length=36), nullable=False),
        sa.Column("agent_key", sa.String(length=64), nullable=False),
        sa.Column("tool_name", sa.String(length=80), nullable=False),
        sa.Column("required_permission", sa.String(length=80), nullable=False),
        sa.Column("is_write_action", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column(
            "arguments_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column(
            "result_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_ai_tool_execs_org_id"),
        sa.ForeignKeyConstraint(
            ["organization_id", "execution_id"],
            ["ai_executions.organization_id", "ai_executions.id"],
            ondelete="CASCADE",
            name="fk_ai_tool_execs_org_exec",
        ),
    )
    op.create_index(
        "ix_ai_tool_executions_organization_id",
        "ai_tool_executions",
        ["organization_id"],
    )
    op.create_index(
        "ix_ai_tool_executions_execution_id",
        "ai_tool_executions",
        ["execution_id"],
    )

    op.create_table(
        "ai_approval_requests",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("execution_id", sa.String(length=36), nullable=False),
        sa.Column("tool_execution_id", sa.String(length=36), nullable=False),
        sa.Column("requested_by_user_id", sa.String(length=36), nullable=False),
        sa.Column("agent_key", sa.String(length=64), nullable=False),
        sa.Column("tool_name", sa.String(length=80), nullable=False),
        sa.Column("required_permission", sa.String(length=80), nullable=False),
        sa.Column("action_summary", sa.String(length=300), nullable=False),
        sa.Column(
            "arguments_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("decided_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("decision_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "execution_result_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "execution_id"],
            ["ai_executions.organization_id", "ai_executions.id"],
            ondelete="CASCADE",
            name="fk_ai_approvals_org_exec",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "tool_execution_id"],
            ["ai_tool_executions.organization_id", "ai_tool_executions.id"],
            ondelete="CASCADE",
            name="fk_ai_approvals_org_tool_exec",
        ),
    )
    op.create_index(
        "ix_ai_approval_requests_organization_id",
        "ai_approval_requests",
        ["organization_id"],
    )
    op.create_index(
        "ix_ai_approval_requests_execution_id",
        "ai_approval_requests",
        ["execution_id"],
    )
    op.create_index(
        "ix_ai_approval_requests_tool_execution_id",
        "ai_approval_requests",
        ["tool_execution_id"],
    )

    for table_name in AI_TABLES:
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
    for table_name in reversed(AI_TABLES):
        op.execute(f"DROP POLICY IF EXISTS {table_name}_org_isolation ON {table_name};")
        op.drop_table(table_name)
