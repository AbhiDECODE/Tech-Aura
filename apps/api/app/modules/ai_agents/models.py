from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.models import Base, JSONVariant, TimestampMixin, utc_now


class AiAgentConfig(TimestampMixin, Base):
    __tablename__ = "ai_agent_configs"
    __table_args__ = (
        UniqueConstraint("organization_id", "agent_key", name="uq_ai_agent_configs_org_key"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    agent_key: Mapped[str] = mapped_column(String(64), nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    provider: Mapped[str] = mapped_column(String(32), default="mock", nullable=False)
    model: Mapped[str] = mapped_column(String(120), default="techaura-mock-1", nullable=False)
    temperature: Mapped[float] = mapped_column(Float, default=0.2, nullable=False)
    max_tokens: Mapped[int] = mapped_column(Integer, default=1200, nullable=False)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    max_retries: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    allowed_tools_json: Mapped[list[str]] = mapped_column(JSONVariant, default=list, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class AiConversation(TimestampMixin, Base):
    __tablename__ = "ai_conversations"
    __table_args__ = (UniqueConstraint("organization_id", "id", name="uq_ai_conversations_org_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    agent_key: Mapped[str] = mapped_column(String(64), default="aura_orchestrator", nullable=False)
    title: Mapped[str] = mapped_column(String(200), default="Executive AI Session", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    context_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)


class AiMessage(Base):
    __tablename__ = "ai_messages"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "conversation_id"],
            ["ai_conversations.organization_id", "ai_conversations.id"],
            ondelete="CASCADE",
            name="fk_ai_messages_org_conversation",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    conversation_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    role: Mapped[str] = mapped_column(String(24), nullable=False)  # user | assistant | system | tool
    agent_key: Mapped[str] = mapped_column(String(64), default="aura_orchestrator", nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict[str, object]] = mapped_column(JSONVariant, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )


class AiKnowledgeBase(TimestampMixin, Base):
    __tablename__ = "ai_knowledge_bases"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_ai_kb_org_id"),
        UniqueConstraint("organization_id", "slug", name="uq_ai_kb_org_slug"),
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
    department_scope: Mapped[str] = mapped_column(String(64), default="company", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class AiDocumentChunk(Base):
    __tablename__ = "ai_document_chunks"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "knowledge_base_id"],
            ["ai_knowledge_bases.organization_id", "ai_knowledge_bases.id"],
            ondelete="CASCADE",
            name="fk_ai_chunks_org_kb",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    knowledge_base_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    source_title: Mapped[str] = mapped_column(String(200), nullable=False)
    source_type: Mapped[str] = mapped_column(String(48), default="document", nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding_json: Mapped[list[float]] = mapped_column(JSONVariant, default=list, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    injection_flagged: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    metadata_json: Mapped[dict[str, object]] = mapped_column(JSONVariant, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )


class AiExecution(TimestampMixin, Base):
    __tablename__ = "ai_executions"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_ai_executions_org_id"),
        ForeignKeyConstraint(
            ["organization_id", "conversation_id"],
            ["ai_conversations.organization_id", "ai_conversations.id"],
            ondelete="CASCADE",
            name="fk_ai_executions_org_conv",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    conversation_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    actor_user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    intent: Mapped[str] = mapped_column(String(80), nullable=False)
    selected_agent_key: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(32), default="mock", nullable=False)
    model: Mapped[str] = mapped_column(String(120), default="techaura-mock-1", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="completed", nullable=False)
    plan_json: Mapped[dict[str, object]] = mapped_column(JSONVariant, default=dict, nullable=False)
    retrieved_chunk_ids_json: Mapped[list[str]] = mapped_column(
        JSONVariant,
        default=list,
        nullable=False,
    )
    response_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    structured_output_json: Mapped[dict[str, object]] = mapped_column(
        JSONVariant,
        default=dict,
        nullable=False,
    )
    input_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_cost_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)


class AiToolExecution(Base):
    __tablename__ = "ai_tool_executions"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_ai_tool_execs_org_id"),
        ForeignKeyConstraint(
            ["organization_id", "execution_id"],
            ["ai_executions.organization_id", "ai_executions.id"],
            ondelete="CASCADE",
            name="fk_ai_tool_execs_org_exec",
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
    agent_key: Mapped[str] = mapped_column(String(64), nullable=False)
    tool_name: Mapped[str] = mapped_column(String(80), nullable=False)
    required_permission: Mapped[str] = mapped_column(String(80), nullable=False)
    is_write_action: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    arguments_json: Mapped[dict[str, object]] = mapped_column(JSONVariant, default=dict, nullable=False)
    result_json: Mapped[dict[str, object]] = mapped_column(JSONVariant, default=dict, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )


class AiApprovalRequest(TimestampMixin, Base):
    __tablename__ = "ai_approval_requests"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "execution_id"],
            ["ai_executions.organization_id", "ai_executions.id"],
            ondelete="CASCADE",
            name="fk_ai_approvals_org_exec",
        ),
        ForeignKeyConstraint(
            ["organization_id", "tool_execution_id"],
            ["ai_tool_executions.organization_id", "ai_tool_executions.id"],
            ondelete="CASCADE",
            name="fk_ai_approvals_org_tool_exec",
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
    tool_execution_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    requested_by_user_id: Mapped[str] = mapped_column(String(36), nullable=False)
    agent_key: Mapped[str] = mapped_column(String(64), nullable=False)
    tool_name: Mapped[str] = mapped_column(String(80), nullable=False)
    required_permission: Mapped[str] = mapped_column(String(80), nullable=False)
    action_summary: Mapped[str] = mapped_column(String(300), nullable=False)
    arguments_json: Mapped[dict[str, object]] = mapped_column(JSONVariant, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    decided_by_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    decision_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    execution_result_json: Mapped[dict[str, object]] = mapped_column(
        JSONVariant,
        default=dict,
        nullable=False,
    )
