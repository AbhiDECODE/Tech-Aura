from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.security import OrganizationContext, require_permission
from app.modules.crm import service
from app.modules.crm.schemas import (
    ContactCreate,
    ContactOut,
    DealCreate,
    DealOut,
    DealStageUpdate,
    FollowUpCreate,
    FollowUpOut,
    InteractionCreate,
    InteractionOut,
    LeadCreate,
    LeadOut,
    PipelineCreate,
    PipelineOut,
    QuotationCreate,
    QuotationOut,
)

router = APIRouter(prefix="/crm", tags=["crm"])


@router.get("/leads", response_model=list[LeadOut])
async def get_leads(
    context: Annotated[OrganizationContext, Depends(require_permission("crm:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[LeadOut]:
    rows = await service.list_leads(session, context.organization_id)
    return [
        LeadOut(
            id=r.id,
            organization_id=r.organization_id,
            company_name=r.company_name,
            contact_name=r.contact_name,
            email=r.email,
            source=r.source,
            status=r.status,
        )
        for r in rows
    ]


@router.post("/leads", response_model=LeadOut, status_code=status.HTTP_201_CREATED)
async def post_lead(
    payload: LeadCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("crm:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> LeadOut:
    r = await service.create_lead(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return LeadOut(
        id=r.id,
        organization_id=r.organization_id,
        company_name=r.company_name,
        contact_name=r.contact_name,
        email=r.email,
        source=r.source,
        status=r.status,
    )


@router.get("/contacts", response_model=list[ContactOut])
async def get_contacts(
    context: Annotated[OrganizationContext, Depends(require_permission("crm:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[ContactOut]:
    rows = await service.list_contacts(session, context.organization_id)
    return [
        ContactOut(
            id=r.id,
            organization_id=r.organization_id,
            full_name=r.full_name,
            email=r.email,
            account_name=r.account_name,
            phone=r.phone,
            title=r.title,
        )
        for r in rows
    ]


@router.post("/contacts", response_model=ContactOut, status_code=status.HTTP_201_CREATED)
async def post_contact(
    payload: ContactCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("crm:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ContactOut:
    r = await service.create_contact(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return ContactOut(
        id=r.id,
        organization_id=r.organization_id,
        full_name=r.full_name,
        email=r.email,
        account_name=r.account_name,
        phone=r.phone,
        title=r.title,
    )


@router.get("/pipelines", response_model=list[PipelineOut])
async def get_pipelines(
    context: Annotated[OrganizationContext, Depends(require_permission("crm:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[PipelineOut]:
    rows = await service.list_pipelines(session, context.organization_id)
    return [
        PipelineOut(
            id=r.id,
            organization_id=r.organization_id,
            name=r.name,
            stages=r.stages_json,
        )
        for r in rows
    ]


@router.post("/pipelines", response_model=PipelineOut, status_code=status.HTTP_201_CREATED)
async def post_pipeline(
    payload: PipelineCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("crm:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> PipelineOut:
    r = await service.create_pipeline(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return PipelineOut(
        id=r.id,
        organization_id=r.organization_id,
        name=r.name,
        stages=r.stages_json,
    )


@router.get("/deals", response_model=list[DealOut])
async def get_deals(
    context: Annotated[OrganizationContext, Depends(require_permission("crm:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[DealOut]:
    rows = await service.list_deals(session, context.organization_id)
    return [
        DealOut(
            id=r.id,
            organization_id=r.organization_id,
            pipeline_id=r.pipeline_id,
            contact_id=r.contact_id,
            account_name=r.account_name,
            title=r.title,
            stage=r.stage,
            value=float(r.value),
            probability=r.probability,
        )
        for r in rows
    ]


@router.post("/deals", response_model=DealOut, status_code=status.HTTP_201_CREATED)
async def post_deal(
    payload: DealCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("crm:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> DealOut:
    r = await service.create_deal(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return DealOut(
        id=r.id,
        organization_id=r.organization_id,
        pipeline_id=r.pipeline_id,
        contact_id=r.contact_id,
        account_name=r.account_name,
        title=r.title,
        stage=r.stage,
        value=float(r.value),
        probability=r.probability,
    )


@router.patch("/deals/{deal_id}/stage", response_model=DealOut)
async def patch_deal_stage(
    deal_id: str,
    payload: DealStageUpdate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("crm:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> DealOut:
    r = await service.update_deal_stage(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        deal_id=deal_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return DealOut(
        id=r.id,
        organization_id=r.organization_id,
        pipeline_id=r.pipeline_id,
        contact_id=r.contact_id,
        account_name=r.account_name,
        title=r.title,
        stage=r.stage,
        value=float(r.value),
        probability=r.probability,
    )


@router.get("/follow-ups", response_model=list[FollowUpOut])
async def get_follow_ups(
    context: Annotated[OrganizationContext, Depends(require_permission("crm:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[FollowUpOut]:
    rows = await service.list_follow_ups(session, context.organization_id)
    return [
        FollowUpOut(
            id=r.id,
            organization_id=r.organization_id,
            deal_id=r.deal_id,
            due_date=r.due_date,
            note=r.note,
            status=r.status,
        )
        for r in rows
    ]


@router.post("/follow-ups", response_model=FollowUpOut, status_code=status.HTTP_201_CREATED)
async def post_follow_up(
    payload: FollowUpCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("crm:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> FollowUpOut:
    r = await service.create_follow_up(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return FollowUpOut(
        id=r.id,
        organization_id=r.organization_id,
        deal_id=r.deal_id,
        due_date=r.due_date,
        note=r.note,
        status=r.status,
    )


@router.get("/quotations", response_model=list[QuotationOut])
async def get_quotations(
    context: Annotated[OrganizationContext, Depends(require_permission("crm:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[QuotationOut]:
    rows = await service.list_quotations(session, context.organization_id)
    return [
        QuotationOut(
            id=r.id,
            organization_id=r.organization_id,
            deal_id=r.deal_id,
            quote_number=r.quote_number,
            amount=float(r.amount),
            valid_until=r.valid_until,
            status=r.status,
        )
        for r in rows
    ]


@router.post("/quotations", response_model=QuotationOut, status_code=status.HTTP_201_CREATED)
async def post_quotation(
    payload: QuotationCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("crm:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> QuotationOut:
    r = await service.create_quotation(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return QuotationOut(
        id=r.id,
        organization_id=r.organization_id,
        deal_id=r.deal_id,
        quote_number=r.quote_number,
        amount=float(r.amount),
        valid_until=r.valid_until,
        status=r.status,
    )


@router.get("/interactions", response_model=list[InteractionOut])
async def get_interactions(
    context: Annotated[OrganizationContext, Depends(require_permission("crm:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[InteractionOut]:
    rows = await service.list_interactions(session, context.organization_id)
    return [
        InteractionOut(
            id=r.id,
            organization_id=r.organization_id,
            deal_id=r.deal_id,
            channel=r.channel,
            summary=r.summary,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post("/interactions", response_model=InteractionOut, status_code=status.HTTP_201_CREATED)
async def post_interaction(
    payload: InteractionCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("crm:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> InteractionOut:
    r = await service.create_interaction(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return InteractionOut(
        id=r.id,
        organization_id=r.organization_id,
        deal_id=r.deal_id,
        channel=r.channel,
        summary=r.summary,
        created_at=r.created_at,
    )
