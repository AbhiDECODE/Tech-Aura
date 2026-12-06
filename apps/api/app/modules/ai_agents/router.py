from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.module_helpers import get_org_record_or_404
from app.core.security import OrganizationContext, require_permission
from app.modules.ai_agents.agents_catalog import ensure_agent_configs
from app.modules.ai_agents.models import (
    AiApprovalRequest,
    AiConversation,
    AiExecution,
    AiMessage,
)
from app.modules.ai_agents.orchestrator import (
    decide_ai_approval,
    run_orchestration,
    to_agent_config_out,
    to_approval_out,
    update_agent_config,
)
from app.modules.ai_agents.rag import (
    create_knowledge_base,
    ingest_document_into_kb,
    list_knowledge_bases,
    vector_search,
)
from app.modules.ai_agents.schemas import (
    AgentConfigOut,
    AgentConfigUpdate,
    ApprovalDecisionInput,
    ApprovalRequestOut,
    ConversationMessageOut,
    ConversationOut,
    DocumentChunkOut,
    ExecutionLogOut,
    KnowledgeBaseCreate,
    KnowledgeBaseOut,
    KnowledgeDocumentIngest,
    KnowledgeSearchHitOut,
    KnowledgeSearchInput,
    OrchestrateRequest,
    OrchestrateResponse,
)

router = APIRouter(prefix="/ai-platform", tags=["ai-platform"])


@router.get("/agents", response_model=list[AgentConfigOut])
async def list_agents(
    context: Annotated[OrganizationContext, Depends(require_permission("ai:invoke"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[AgentConfigOut]:
    configs = await ensure_agent_configs(session, context.organization_id)
    await session.commit()
    return [to_agent_config_out(c) for c in configs]


@router.patch("/agents/{agent_key}", response_model=AgentConfigOut)
async def patch_agent_config(
    agent_key: str,
    payload: AgentConfigUpdate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("ai:manage"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AgentConfigOut:
    cfg = await update_agent_config(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        agent_key=agent_key,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return to_agent_config_out(cfg)


@router.post("/orchestrate", response_model=OrchestrateResponse)
async def orchestrate_ai_request(
    payload: OrchestrateRequest,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("ai:invoke"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> OrchestrateResponse:
    result = await run_orchestration(
        session,
        context=context,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return result


@router.get("/conversations", response_model=list[ConversationOut])
async def list_conversations(
    context: Annotated[OrganizationContext, Depends(require_permission("ai:invoke"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[ConversationOut]:
    stmt = (
        select(AiConversation)
        .where(
            AiConversation.organization_id == context.organization_id,
            AiConversation.user_id == context.user_id,
        )
        .order_by(desc(AiConversation.updated_at))
        .limit(40)
    )
    rows = list((await session.execute(stmt)).scalars().all())
    return [
        ConversationOut(
            id=r.id,
            organization_id=r.organization_id,
            user_id=r.user_id,
            agent_key=r.agent_key,
            title=r.title,
            status=r.status,
            updated_at=r.updated_at,
        )
        for r in rows
    ]


@router.get("/conversations/{conversation_id}/messages", response_model=list[ConversationMessageOut])
async def list_conversation_messages(
    conversation_id: str,
    context: Annotated[OrganizationContext, Depends(require_permission("ai:invoke"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[ConversationMessageOut]:
    await get_org_record_or_404(
        session,
        AiConversation,
        organization_id=context.organization_id,
        record_id=conversation_id,
        entity_name="AI conversation",
    )
    stmt = (
        select(AiMessage)
        .where(
            AiMessage.organization_id == context.organization_id,
            AiMessage.conversation_id == conversation_id,
        )
        .order_by(AiMessage.created_at.asc())
    )
    rows = list((await session.execute(stmt)).scalars().all())
    return [
        ConversationMessageOut(
            id=m.id,
            conversation_id=m.conversation_id,
            role=m.role,
            agent_key=m.agent_key,
            content=m.content,
            metadata=dict(m.metadata_json),
            created_at=m.created_at,
        )
        for m in rows
    ]


@router.get("/knowledge-bases", response_model=list[KnowledgeBaseOut])
async def get_knowledge_bases(
    context: Annotated[OrganizationContext, Depends(require_permission("ai:invoke"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[KnowledgeBaseOut]:
    kbs = await list_knowledge_bases(session, context.organization_id)
    return [
        KnowledgeBaseOut(
            id=kb.id,
            organization_id=kb.organization_id,
            name=kb.name,
            slug=kb.slug,
            department_scope=kb.department_scope,
            description=kb.description,
            is_active=kb.is_active,
            created_at=kb.created_at,
        )
        for kb in kbs
    ]


@router.post("/knowledge-bases", response_model=KnowledgeBaseOut, status_code=201)
async def create_kb_route(
    payload: KnowledgeBaseCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("documents:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> KnowledgeBaseOut:
    kb = await create_knowledge_base(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        name=payload.name,
        slug=payload.slug,
        department_scope=payload.department_scope,
        description=payload.description,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return KnowledgeBaseOut(
        id=kb.id,
        organization_id=kb.organization_id,
        name=kb.name,
        slug=kb.slug,
        department_scope=kb.department_scope,
        description=kb.description,
        is_active=kb.is_active,
        created_at=kb.created_at,
    )


@router.post(
    "/knowledge-bases/{kb_id}/documents",
    response_model=list[DocumentChunkOut],
    status_code=201,
)
async def ingest_kb_document(
    kb_id: str,
    payload: KnowledgeDocumentIngest,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("documents:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[DocumentChunkOut]:
    chunks = await ingest_document_into_kb(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        knowledge_base_id=kb_id,
        source_title=payload.source_title,
        source_type=payload.source_type,
        content=payload.content,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return [
        DocumentChunkOut(
            id=c.id,
            knowledge_base_id=c.knowledge_base_id,
            source_title=c.source_title,
            source_type=c.source_type,
            chunk_index=c.chunk_index,
            token_count=c.token_count,
            injection_flagged=c.injection_flagged,
            created_at=c.created_at,
        )
        for c in chunks
    ]


@router.post("/knowledge-bases/search", response_model=list[KnowledgeSearchHitOut])
async def search_knowledge_base_route(
    payload: KnowledgeSearchInput,
    context: Annotated[OrganizationContext, Depends(require_permission("ai:invoke"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[KnowledgeSearchHitOut]:
    hits = await vector_search(
        session,
        organization_id=context.organization_id,
        query=payload.query,
        top_k=payload.top_k,
        knowledge_base_id=payload.knowledge_base_id,
    )
    return [
        KnowledgeSearchHitOut(
            chunk_id=h.chunk_id,
            knowledge_base_id=h.knowledge_base_id,
            source_title=h.source_title,
            source_type=h.source_type,
            chunk_index=h.chunk_index,
            similarity=h.similarity,
            injection_flagged=h.injection_flagged,
            excerpt=h.raw_content[:260],
        )
        for h in hits
    ]


@router.get("/executions", response_model=list[ExecutionLogOut])
async def list_ai_executions(
    context: Annotated[OrganizationContext, Depends(require_permission("ai:invoke"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
) -> list[ExecutionLogOut]:
    stmt = (
        select(AiExecution)
        .where(AiExecution.organization_id == context.organization_id)
        .order_by(desc(AiExecution.created_at))
        .limit(limit)
    )
    rows = list((await session.execute(stmt)).scalars().all())
    return [
        ExecutionLogOut(
            id=r.id,
            organization_id=r.organization_id,
            conversation_id=r.conversation_id,
            actor_user_id=r.actor_user_id,
            intent=r.intent,
            selected_agent_key=r.selected_agent_key,
            provider=r.provider,
            model=r.model,
            status=r.status,
            input_tokens=r.input_tokens,
            output_tokens=r.output_tokens,
            total_tokens=r.total_tokens,
            estimated_cost_usd=float(r.estimated_cost_usd),
            latency_ms=r.latency_ms,
            attempts=r.attempts,
            error_code=r.error_code,
            error_message=r.error_message,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.get("/approvals", response_model=list[ApprovalRequestOut])
async def list_ai_approvals(
    context: Annotated[OrganizationContext, Depends(require_permission("ai:invoke"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[ApprovalRequestOut]:
    stmt = (
        select(AiApprovalRequest)
        .where(AiApprovalRequest.organization_id == context.organization_id)
        .order_by(desc(AiApprovalRequest.created_at))
        .limit(50)
    )
    rows = list((await session.execute(stmt)).scalars().all())
    return [to_approval_out(r) for r in rows]


@router.post("/approvals/{approval_id}/decide", response_model=ApprovalRequestOut)
async def decide_ai_approval_route(
    approval_id: str,
    payload: ApprovalDecisionInput,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("ai:invoke"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ApprovalRequestOut:
    apr = await decide_ai_approval(
        session,
        context=context,
        approval_id=approval_id,
        decision=payload.decision,
        note=payload.note,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return to_approval_out(apr)
