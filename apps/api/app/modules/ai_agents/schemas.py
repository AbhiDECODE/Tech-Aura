from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class AgentConfigOut(BaseModel):
    id: str
    organization_id: str
    agent_key: str
    display_name: str
    description: str
    provider: str
    model: str
    temperature: float
    max_tokens: int
    timeout_seconds: int
    max_retries: int
    system_prompt: str
    allowed_tools: list[str]
    is_enabled: bool


class AgentConfigUpdate(BaseModel):
    provider: Literal["mock", "openai", "anthropic", "gemini"] | None = None
    model: str | None = Field(default=None, min_length=2, max_length=120)
    temperature: float | None = Field(default=None, ge=0.0, le=1.0)
    max_tokens: int | None = Field(default=None, ge=64, le=8192)
    timeout_seconds: int | None = Field(default=None, ge=2, le=120)
    max_retries: int | None = Field(default=None, ge=0, le=5)
    system_prompt: str | None = Field(default=None, min_length=10, max_length=4000)
    is_enabled: bool | None = None


class ProposedToolCallInput(BaseModel):
    tool_name: str = Field(min_length=2, max_length=80)
    arguments: dict[str, Any] = Field(default_factory=dict)


class OrchestrateRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=8000)
    conversation_id: str | None = None
    agent_key: str | None = None
    knowledge_base_id: str | None = None
    proposed_tools: list[ProposedToolCallInput] = Field(default_factory=list, max_length=6)
    include_rag: bool = True
    top_k: int = Field(default=3, ge=1, le=8)


class ToolExecutionOut(BaseModel):
    id: str
    tool_name: str
    required_permission: str
    is_write_action: bool
    status: str
    arguments: dict[str, Any]
    result: dict[str, Any]
    error_message: str | None


class RagCitationOut(BaseModel):
    chunk_id: str
    source_title: str
    source_type: str
    similarity: float
    injection_flagged: bool


class ApprovalRequestOut(BaseModel):
    id: str
    organization_id: str
    execution_id: str
    tool_execution_id: str
    requested_by_user_id: str
    agent_key: str
    tool_name: str
    required_permission: str
    action_summary: str
    arguments: dict[str, Any]
    status: str
    decided_by_user_id: str | None
    decision_note: str
    decided_at: datetime | None
    execution_result: dict[str, Any]
    created_at: datetime


class ApprovalDecisionInput(BaseModel):
    decision: Literal["approved", "rejected"]
    note: str = Field(default="", max_length=500)


class OrchestrateResponse(BaseModel):
    execution_id: str
    conversation_id: str
    organization_id: str
    intent: str
    selected_agent_key: str
    provider: str
    model: str
    status: str
    response_text: str
    structured_output: dict[str, Any]
    plan: dict[str, Any]
    rag_citations: list[RagCitationOut]
    tool_executions: list[ToolExecutionOut]
    pending_approvals: list[ApprovalRequestOut]
    input_tokens: int
    output_tokens: int
    total_tokens: int
    estimated_cost_usd: float
    latency_ms: int
    attempts: int
    error_code: str | None
    error_message: str | None


class ConversationOut(BaseModel):
    id: str
    organization_id: str
    user_id: str
    agent_key: str
    title: str
    status: str
    updated_at: datetime


class ConversationMessageOut(BaseModel):
    id: str
    conversation_id: str
    role: str
    agent_key: str
    content: str
    metadata: dict[str, Any]
    created_at: datetime


class KnowledgeBaseCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    slug: str = Field(min_length=2, max_length=80, pattern="^[a-z0-9-]+$")
    department_scope: str = Field(default="company", min_length=2, max_length=64)
    description: str = Field(default="", max_length=500)


class KnowledgeBaseOut(BaseModel):
    id: str
    organization_id: str
    name: str
    slug: str
    department_scope: str
    description: str
    is_active: bool
    created_at: datetime


class KnowledgeDocumentIngest(BaseModel):
    source_title: str = Field(min_length=2, max_length=200)
    source_type: Literal["policy", "handbook", "sop", "finance_note", "support_kb", "document"] = (
        "document"
    )
    content: str = Field(min_length=10, max_length=40000)


class DocumentChunkOut(BaseModel):
    id: str
    knowledge_base_id: str
    source_title: str
    source_type: str
    chunk_index: int
    token_count: int
    injection_flagged: bool
    created_at: datetime


class KnowledgeSearchInput(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    knowledge_base_id: str | None = None
    top_k: int = Field(default=4, ge=1, le=10)


class KnowledgeSearchHitOut(BaseModel):
    chunk_id: str
    knowledge_base_id: str
    source_title: str
    source_type: str
    chunk_index: int
    similarity: float
    injection_flagged: bool
    excerpt: str


class ExecutionLogOut(BaseModel):
    id: str
    organization_id: str
    conversation_id: str
    actor_user_id: str
    intent: str
    selected_agent_key: str
    provider: str
    model: str
    status: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    estimated_cost_usd: float
    latency_ms: int
    attempts: int
    error_code: str | None
    error_message: str | None
    created_at: datetime
