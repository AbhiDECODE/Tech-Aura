from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.security import OrganizationContext, require_permission
from app.modules.support import service
from app.modules.support.schemas import (
    EscalationCreate,
    EscalationOut,
    KbArticleCreate,
    KbArticleOut,
    SlaSummaryOut,
    TicketCreate,
    TicketMessageCreate,
    TicketMessageOut,
    TicketOut,
)

router = APIRouter(prefix="/support", tags=["support"])


@router.get("/sla-summary", response_model=SlaSummaryOut)
async def get_sla_summary(
    context: Annotated[OrganizationContext, Depends(require_permission("support:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> SlaSummaryOut:
    return await service.compute_sla_summary(session, context.organization_id)


@router.get("/tickets", response_model=list[TicketOut])
async def get_tickets(
    context: Annotated[OrganizationContext, Depends(require_permission("support:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[TicketOut]:
    rows = await service.list_tickets(session, context.organization_id)
    return [service.to_ticket_out(r) for r in rows]


@router.post("/tickets", response_model=TicketOut, status_code=status.HTTP_201_CREATED)
async def post_ticket(
    payload: TicketCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("support:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TicketOut:
    r = await service.create_ticket(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return service.to_ticket_out(r)


@router.patch("/tickets/{ticket_id}/resolve", response_model=TicketOut)
async def patch_resolve_ticket(
    ticket_id: str,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("support:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TicketOut:
    r = await service.resolve_ticket(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        ticket_id=ticket_id,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return service.to_ticket_out(r)


@router.get("/tickets/{ticket_id}/messages", response_model=list[TicketMessageOut])
async def get_ticket_messages(
    ticket_id: str,
    context: Annotated[OrganizationContext, Depends(require_permission("support:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[TicketMessageOut]:
    rows = await service.list_ticket_messages(
        session,
        organization_id=context.organization_id,
        ticket_id=ticket_id,
    )
    return [
        TicketMessageOut(
            id=r.id,
            organization_id=r.organization_id,
            ticket_id=r.ticket_id,
            sender_type=r.sender_type,
            body=r.body,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post(
    "/tickets/{ticket_id}/messages",
    response_model=TicketMessageOut,
    status_code=status.HTTP_201_CREATED,
)
async def post_ticket_message(
    ticket_id: str,
    payload: TicketMessageCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("support:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TicketMessageOut:
    r = await service.add_ticket_message(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        ticket_id=ticket_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return TicketMessageOut(
        id=r.id,
        organization_id=r.organization_id,
        ticket_id=r.ticket_id,
        sender_type=r.sender_type,
        body=r.body,
        created_at=r.created_at,
    )


@router.get("/kb", response_model=list[KbArticleOut])
async def get_kb_articles(
    context: Annotated[OrganizationContext, Depends(require_permission("support:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[KbArticleOut]:
    rows = await service.list_kb_articles(session, context.organization_id)
    return [
        KbArticleOut(
            id=r.id,
            organization_id=r.organization_id,
            slug=r.slug,
            title=r.title,
            category=r.category,
            content=r.content,
            is_published=r.is_published,
        )
        for r in rows
    ]


@router.post("/kb", response_model=KbArticleOut, status_code=status.HTTP_201_CREATED)
async def post_kb_article(
    payload: KbArticleCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("support:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> KbArticleOut:
    r = await service.create_kb_article(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return KbArticleOut(
        id=r.id,
        organization_id=r.organization_id,
        slug=r.slug,
        title=r.title,
        category=r.category,
        content=r.content,
        is_published=r.is_published,
    )


@router.get("/escalations", response_model=list[EscalationOut])
async def get_escalations(
    context: Annotated[OrganizationContext, Depends(require_permission("support:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[EscalationOut]:
    rows = await service.list_escalations(session, context.organization_id)
    return [
        EscalationOut(
            id=r.id,
            organization_id=r.organization_id,
            ticket_id=r.ticket_id,
            severity=r.severity,
            reason=r.reason,
            status=r.status,
        )
        for r in rows
    ]


@router.post("/escalations", response_model=EscalationOut, status_code=status.HTTP_201_CREATED)
async def post_escalation(
    payload: EscalationCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("support:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> EscalationOut:
    r = await service.create_escalation(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return EscalationOut(
        id=r.id,
        organization_id=r.organization_id,
        ticket_id=r.ticket_id,
        severity=r.severity,
        reason=r.reason,
        status=r.status,
    )
