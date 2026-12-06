from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError
from app.core.module_helpers import get_org_record_or_404
from app.modules.support.models import (
    SupEscalation,
    SupKbArticle,
    SupTicket,
    SupTicketMessage,
)
from app.modules.support.schemas import (
    EscalationCreate,
    KbArticleCreate,
    SlaSummaryOut,
    TicketCreate,
    TicketMessageCreate,
    TicketOut,
)
from app.services.audit_service import record_audit_event


def _is_sla_breached(ticket: SupTicket, now: datetime) -> bool:
    due = ticket.sla_due_at
    if due.tzinfo is None:
        due = due.replace(tzinfo=UTC)
    return ticket.status != "resolved" and due < now


def to_ticket_out(ticket: SupTicket) -> TicketOut:
    now = datetime.now(UTC)
    return TicketOut(
        id=ticket.id,
        organization_id=ticket.organization_id,
        ticket_number=ticket.ticket_number,
        customer_email=ticket.customer_email,
        subject=ticket.subject,
        priority=ticket.priority,
        status=ticket.status,
        sla_due_at=ticket.sla_due_at,
        sla_breached=_is_sla_breached(ticket, now),
    )


async def list_tickets(session: AsyncSession, organization_id: str) -> list[SupTicket]:
    stmt = (
        select(SupTicket)
        .where(SupTicket.organization_id == organization_id)
        .order_by(desc(SupTicket.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_ticket(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: TicketCreate,
    ip_address: str | None = None,
) -> SupTicket:
    sla_due = datetime.now(UTC) + timedelta(hours=payload.sla_hours)
    ticket = SupTicket(
        organization_id=organization_id,
        ticket_number=payload.ticket_number.strip().upper(),
        customer_email=str(payload.customer_email).lower(),
        subject=payload.subject.strip(),
        priority=payload.priority,
        sla_due_at=sla_due,
    )
    session.add(ticket)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise ConflictError("Ticket number already exists in organization.") from exc
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="support.ticket.created",
        resource_type="sup_ticket",
        resource_id=ticket.id,
        ip_address=ip_address,
        metadata={"ticket_number": ticket.ticket_number},
    )
    return ticket


async def resolve_ticket(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    ticket_id: str,
    ip_address: str | None = None,
) -> SupTicket:
    ticket = await get_org_record_or_404(
        session,
        SupTicket,
        organization_id=organization_id,
        record_id=ticket_id,
        entity_name="Ticket",
    )
    ticket.status = "resolved"
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="support.ticket.resolved",
        resource_type="sup_ticket",
        resource_id=ticket.id,
        ip_address=ip_address,
    )
    return ticket


async def list_ticket_messages(
    session: AsyncSession,
    *,
    organization_id: str,
    ticket_id: str,
) -> list[SupTicketMessage]:
    await get_org_record_or_404(
        session,
        SupTicket,
        organization_id=organization_id,
        record_id=ticket_id,
        entity_name="Ticket",
    )
    stmt = (
        select(SupTicketMessage)
        .where(
            SupTicketMessage.organization_id == organization_id,
            SupTicketMessage.ticket_id == ticket_id,
        )
        .order_by(SupTicketMessage.created_at.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def add_ticket_message(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    ticket_id: str,
    payload: TicketMessageCreate,
    ip_address: str | None = None,
) -> SupTicketMessage:
    ticket = await get_org_record_or_404(
        session,
        SupTicket,
        organization_id=organization_id,
        record_id=ticket_id,
        entity_name="Ticket",
    )
    if payload.sender_type == "agent" and ticket.first_responded_at is None:
        ticket.first_responded_at = datetime.now(UTC)

    msg = SupTicketMessage(
        organization_id=organization_id,
        ticket_id=ticket_id,
        sender_type=payload.sender_type,
        sender_user_id=actor_user_id if payload.sender_type == "agent" else None,
        body=payload.body.strip(),
    )
    session.add(msg)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="support.ticket.replied",
        resource_type="sup_ticket_message",
        resource_id=msg.id,
        ip_address=ip_address,
    )
    return msg


async def list_kb_articles(session: AsyncSession, organization_id: str) -> list[SupKbArticle]:
    stmt = (
        select(SupKbArticle)
        .where(SupKbArticle.organization_id == organization_id)
        .order_by(SupKbArticle.title.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_kb_article(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: KbArticleCreate,
    ip_address: str | None = None,
) -> SupKbArticle:
    art = SupKbArticle(
        organization_id=organization_id,
        slug=payload.slug.strip().lower(),
        title=payload.title.strip(),
        category=payload.category.strip(),
        content=payload.content.strip(),
        is_published=payload.is_published,
    )
    session.add(art)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise ConflictError("Knowledge base article slug already exists.") from exc
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="support.kb.created",
        resource_type="sup_kb_article",
        resource_id=art.id,
        ip_address=ip_address,
    )
    return art


async def list_escalations(session: AsyncSession, organization_id: str) -> list[SupEscalation]:
    stmt = (
        select(SupEscalation)
        .where(SupEscalation.organization_id == organization_id)
        .order_by(desc(SupEscalation.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_escalation(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: EscalationCreate,
    ip_address: str | None = None,
) -> SupEscalation:
    ticket = await get_org_record_or_404(
        session,
        SupTicket,
        organization_id=organization_id,
        record_id=payload.ticket_id,
        entity_name="Ticket",
    )
    ticket.status = "escalated"
    esc = SupEscalation(
        organization_id=organization_id,
        ticket_id=ticket.id,
        severity=payload.severity,
        reason=payload.reason.strip(),
        escalated_by_user_id=actor_user_id,
    )
    session.add(esc)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="support.ticket.escalated",
        resource_type="sup_escalation",
        resource_id=esc.id,
        ip_address=ip_address,
        metadata={"ticket_id": ticket.id, "severity": payload.severity},
    )
    return esc


async def compute_sla_summary(session: AsyncSession, organization_id: str) -> SlaSummaryOut:
    tickets = await list_tickets(session, organization_id)
    now = datetime.now(UTC)
    return SlaSummaryOut(
        total_tickets=len(tickets),
        open_tickets=sum(1 for t in tickets if t.status == "open"),
        escalated_tickets=sum(1 for t in tickets if t.status == "escalated"),
        resolved_tickets=sum(1 for t in tickets if t.status == "resolved"),
        sla_breached_count=sum(1 for t in tickets if _is_sla_breached(t, now)),
    )
