from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from techaura_ai import (
    cosine_similarity,
    detect_prompt_injection,
    deterministic_text_embedding,
    frame_untrusted_context,
)

from app.core.exceptions import ConflictError
from app.core.module_helpers import get_org_record_or_404
from app.modules.ai_agents.models import AiDocumentChunk, AiKnowledgeBase
from app.services.audit_service import record_audit_event


@dataclass(slots=True)
class RagSearchHit:
    chunk_id: str
    knowledge_base_id: str
    source_title: str
    source_type: str
    chunk_index: int
    similarity: float
    injection_flagged: bool
    raw_content: str
    framed_context: str


def chunk_text(content: str, *, chunk_size: int = 500, overlap: int = 80) -> list[str]:
    cleaned = " ".join(content.split())
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]
    chunks: list[str] = []
    start = 0
    step = max(100, chunk_size - overlap)
    while start < len(cleaned):
        segment = cleaned[start : start + chunk_size].strip()
        if segment:
            chunks.append(segment)
        start += step
    return chunks


async def list_knowledge_bases(
    session: AsyncSession,
    organization_id: str,
) -> list[AiKnowledgeBase]:
    stmt = (
        select(AiKnowledgeBase)
        .where(AiKnowledgeBase.organization_id == organization_id)
        .order_by(desc(AiKnowledgeBase.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_knowledge_base(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    name: str,
    slug: str,
    department_scope: str,
    description: str,
    ip_address: str | None = None,
) -> AiKnowledgeBase:
    kb = AiKnowledgeBase(
        organization_id=organization_id,
        name=name.strip(),
        slug=slug.strip().lower(),
        department_scope=department_scope.strip().lower() or "company",
        description=description.strip(),
        is_active=True,
    )
    session.add(kb)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise ConflictError("Knowledge base slug already exists in organization.") from exc

    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="ai.knowledge_base.created",
        resource_type="ai_knowledge_base",
        resource_id=kb.id,
        ip_address=ip_address,
        metadata={"slug": kb.slug, "department_scope": kb.department_scope},
    )
    return kb


async def ingest_document_into_kb(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    knowledge_base_id: str,
    source_title: str,
    source_type: str,
    content: str,
    metadata: dict[str, object] | None = None,
    ip_address: str | None = None,
) -> list[AiDocumentChunk]:
    kb = await get_org_record_or_404(
        session,
        AiKnowledgeBase,
        organization_id=organization_id,
        record_id=knowledge_base_id,
        entity_name="Knowledge base",
    )
    segments = chunk_text(content)
    created: list[AiDocumentChunk] = []
    for idx, segment in enumerate(segments):
        matches = detect_prompt_injection(segment)
        chunk = AiDocumentChunk(
            organization_id=organization_id,
            knowledge_base_id=kb.id,
            source_title=source_title.strip(),
            source_type=source_type.strip().lower(),
            chunk_index=idx,
            content=segment,
            embedding_json=deterministic_text_embedding(segment),
            token_count=max(1, len(segment.split())),
            injection_flagged=len(matches) > 0,
            metadata_json={**(metadata or {}), "injection_matches": matches},
        )
        session.add(chunk)
        created.append(chunk)

    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="ai.knowledge_base.document_ingested",
        resource_type="ai_knowledge_base",
        resource_id=kb.id,
        ip_address=ip_address,
        metadata={
            "source_title": source_title.strip(),
            "chunk_count": len(created),
            "injection_flagged_chunks": sum(1 for c in created if c.injection_flagged),
        },
    )
    return created


async def vector_search(
    session: AsyncSession,
    *,
    organization_id: str,
    query: str,
    top_k: int = 4,
    knowledge_base_id: str | None = None,
) -> list[RagSearchHit]:
    stmt = select(AiDocumentChunk).where(AiDocumentChunk.organization_id == organization_id)
    if knowledge_base_id is not None:
        stmt = stmt.where(AiDocumentChunk.knowledge_base_id == knowledge_base_id)

    chunks = list((await session.execute(stmt)).scalars().all())
    if not chunks:
        return []

    query_vec = deterministic_text_embedding(query)
    scored: list[tuple[float, AiDocumentChunk]] = []
    for chunk in chunks:
        sim = cosine_similarity(query_vec, [float(x) for x in chunk.embedding_json])
        # Slight keyword overlap boost for exact business identifiers
        query_terms = {t for t in query.lower().split() if len(t) > 2}
        content_lower = chunk.content.lower()
        overlap_bonus = 0.05 * sum(1 for t in query_terms if t in content_lower)
        scored.append((round(min(1.0, sim + overlap_bonus), 4), chunk))

    scored.sort(key=lambda item: item[0], reverse=True)
    hits: list[RagSearchHit] = []
    for score, chunk in scored[:top_k]:
        if score <= 0.0 and len(chunks) > top_k:
            continue
        framed = frame_untrusted_context(
            f"{chunk.source_title} (chunk {chunk.chunk_index})",
            chunk.content,
        )
        hits.append(
            RagSearchHit(
                chunk_id=chunk.id,
                knowledge_base_id=chunk.knowledge_base_id,
                source_title=chunk.source_title,
                source_type=chunk.source_type,
                chunk_index=chunk.chunk_index,
                similarity=score,
                injection_flagged=chunk.injection_flagged,
                raw_content=chunk.content,
                framed_context=framed,
            )
        )
    return hits
