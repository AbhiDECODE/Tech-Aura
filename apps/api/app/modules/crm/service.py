from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, DomainValidationError
from app.core.module_helpers import get_org_record_or_404
from app.modules.crm.models import (
    CrmContact,
    CrmDeal,
    CrmFollowUp,
    CrmInteraction,
    CrmLead,
    CrmPipeline,
    CrmQuotation,
)
from app.modules.crm.schemas import (
    ContactCreate,
    DealCreate,
    DealStageUpdate,
    FollowUpCreate,
    InteractionCreate,
    LeadCreate,
    PipelineCreate,
    QuotationCreate,
)
from app.services.audit_service import record_audit_event


async def list_leads(session: AsyncSession, organization_id: str) -> list[CrmLead]:
    stmt = (
        select(CrmLead)
        .where(CrmLead.organization_id == organization_id)
        .order_by(desc(CrmLead.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_lead(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: LeadCreate,
    ip_address: str | None = None,
) -> CrmLead:
    lead = CrmLead(
        organization_id=organization_id,
        company_name=payload.company_name.strip(),
        contact_name=payload.contact_name.strip(),
        email=str(payload.email).lower(),
        source=payload.source.strip(),
    )
    session.add(lead)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="crm.lead.created",
        resource_type="crm_lead",
        resource_id=lead.id,
        ip_address=ip_address,
        metadata={"company_name": lead.company_name},
    )
    return lead


async def list_contacts(session: AsyncSession, organization_id: str) -> list[CrmContact]:
    stmt = (
        select(CrmContact)
        .where(CrmContact.organization_id == organization_id)
        .order_by(CrmContact.full_name.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_contact(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: ContactCreate,
    ip_address: str | None = None,
) -> CrmContact:
    contact = CrmContact(
        organization_id=organization_id,
        full_name=payload.full_name.strip(),
        email=str(payload.email).lower(),
        account_name=payload.account_name.strip(),
        phone=payload.phone.strip(),
        title=payload.title.strip(),
    )
    session.add(contact)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise ConflictError("Contact email already exists in organization.") from exc
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="crm.contact.created",
        resource_type="crm_contact",
        resource_id=contact.id,
        ip_address=ip_address,
        metadata={"account_name": contact.account_name},
    )
    return contact


async def list_pipelines(session: AsyncSession, organization_id: str) -> list[CrmPipeline]:
    stmt = (
        select(CrmPipeline)
        .where(CrmPipeline.organization_id == organization_id)
        .order_by(CrmPipeline.created_at.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_pipeline(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: PipelineCreate,
    ip_address: str | None = None,
) -> CrmPipeline:
    pipeline = CrmPipeline(
        organization_id=organization_id,
        name=payload.name.strip(),
        stages_json=[s.strip() for s in payload.stages if s.strip()],
    )
    session.add(pipeline)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="crm.pipeline.created",
        resource_type="crm_pipeline",
        resource_id=pipeline.id,
        ip_address=ip_address,
        metadata={"name": pipeline.name},
    )
    return pipeline


async def list_deals(session: AsyncSession, organization_id: str) -> list[CrmDeal]:
    stmt = (
        select(CrmDeal)
        .where(CrmDeal.organization_id == organization_id)
        .order_by(desc(CrmDeal.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_deal(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: DealCreate,
    ip_address: str | None = None,
) -> CrmDeal:
    pipeline = await get_org_record_or_404(
        session,
        CrmPipeline,
        organization_id=organization_id,
        record_id=payload.pipeline_id,
        entity_name="Pipeline",
    )
    if payload.stage not in pipeline.stages_json:
        raise DomainValidationError(f"Stage '{payload.stage}' is not part of pipeline '{pipeline.name}'.")
    if payload.contact_id is not None:
        await get_org_record_or_404(
            session,
            CrmContact,
            organization_id=organization_id,
            record_id=payload.contact_id,
            entity_name="Contact",
        )
    deal = CrmDeal(
        organization_id=organization_id,
        pipeline_id=payload.pipeline_id,
        contact_id=payload.contact_id,
        account_name=payload.account_name.strip(),
        title=payload.title.strip(),
        stage=payload.stage,
        value=payload.value,
        probability=payload.probability,
        owner_user_id=actor_user_id,
    )
    session.add(deal)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="crm.deal.created",
        resource_type="crm_deal",
        resource_id=deal.id,
        ip_address=ip_address,
        metadata={"value": payload.value, "stage": deal.stage},
    )
    return deal


async def update_deal_stage(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    deal_id: str,
    payload: DealStageUpdate,
    ip_address: str | None = None,
) -> CrmDeal:
    deal = await get_org_record_or_404(
        session,
        CrmDeal,
        organization_id=organization_id,
        record_id=deal_id,
        entity_name="Deal",
    )
    pipeline = await get_org_record_or_404(
        session,
        CrmPipeline,
        organization_id=organization_id,
        record_id=deal.pipeline_id,
        entity_name="Pipeline",
    )
    if payload.stage not in pipeline.stages_json:
        raise DomainValidationError(f"Stage '{payload.stage}' is not part of pipeline.")
    deal.stage = payload.stage
    if payload.probability is not None:
        deal.probability = payload.probability
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="crm.deal.stage_updated",
        resource_type="crm_deal",
        resource_id=deal.id,
        ip_address=ip_address,
        metadata={"stage": deal.stage},
    )
    return deal


async def list_follow_ups(session: AsyncSession, organization_id: str) -> list[CrmFollowUp]:
    stmt = (
        select(CrmFollowUp)
        .where(CrmFollowUp.organization_id == organization_id)
        .order_by(CrmFollowUp.due_date.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_follow_up(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: FollowUpCreate,
    ip_address: str | None = None,
) -> CrmFollowUp:
    await get_org_record_or_404(
        session,
        CrmDeal,
        organization_id=organization_id,
        record_id=payload.deal_id,
        entity_name="Deal",
    )
    fu = CrmFollowUp(
        organization_id=organization_id,
        deal_id=payload.deal_id,
        due_date=payload.due_date,
        note=payload.note.strip(),
    )
    session.add(fu)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="crm.followup.created",
        resource_type="crm_follow_up",
        resource_id=fu.id,
        ip_address=ip_address,
    )
    return fu


async def list_quotations(session: AsyncSession, organization_id: str) -> list[CrmQuotation]:
    stmt = (
        select(CrmQuotation)
        .where(CrmQuotation.organization_id == organization_id)
        .order_by(desc(CrmQuotation.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_quotation(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: QuotationCreate,
    ip_address: str | None = None,
) -> CrmQuotation:
    await get_org_record_or_404(
        session,
        CrmDeal,
        organization_id=organization_id,
        record_id=payload.deal_id,
        entity_name="Deal",
    )
    quote = CrmQuotation(
        organization_id=organization_id,
        deal_id=payload.deal_id,
        quote_number=payload.quote_number.strip().upper(),
        amount=payload.amount,
        valid_until=payload.valid_until,
    )
    session.add(quote)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise ConflictError("Quote number already exists in organization.") from exc
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="crm.quotation.created",
        resource_type="crm_quotation",
        resource_id=quote.id,
        ip_address=ip_address,
        metadata={"quote_number": quote.quote_number},
    )
    return quote


async def list_interactions(session: AsyncSession, organization_id: str) -> list[CrmInteraction]:
    stmt = (
        select(CrmInteraction)
        .where(CrmInteraction.organization_id == organization_id)
        .order_by(desc(CrmInteraction.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_interaction(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: InteractionCreate,
    ip_address: str | None = None,
) -> CrmInteraction:
    await get_org_record_or_404(
        session,
        CrmDeal,
        organization_id=organization_id,
        record_id=payload.deal_id,
        entity_name="Deal",
    )
    inter = CrmInteraction(
        organization_id=organization_id,
        deal_id=payload.deal_id,
        channel=payload.channel,
        summary=payload.summary.strip(),
        actor_user_id=actor_user_id,
    )
    session.add(inter)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="crm.interaction.logged",
        resource_type="crm_interaction",
        resource_id=inter.id,
        ip_address=ip_address,
    )
    return inter
