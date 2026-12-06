from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.security import OrganizationContext, require_permission
from app.modules.marketing import service
from app.modules.marketing.models import MktCampaign
from app.modules.marketing.schemas import (
    CampaignCreate,
    CampaignMetricsUpdate,
    CampaignOut,
    ContentItemCreate,
    ContentItemOut,
    EmailCampaignCreate,
    EmailCampaignOut,
    MarketingAssetCreate,
    MarketingAssetOut,
)

router = APIRouter(prefix="/marketing", tags=["marketing"])


def _to_campaign_out(r: MktCampaign) -> CampaignOut:
    ctr = round((r.clicks / r.impressions) * 100, 2) if r.impressions > 0 else 0.0
    return CampaignOut(
        id=r.id,
        organization_id=r.organization_id,
        name=r.name,
        channel=r.channel,
        budget=float(r.budget),
        spend=float(r.spend),
        leads_generated=r.leads_generated,
        impressions=r.impressions,
        clicks=r.clicks,
        ctr_percent=ctr,
        status=r.status,
    )


@router.get("/campaigns", response_model=list[CampaignOut])
async def get_campaigns(
    context: Annotated[OrganizationContext, Depends(require_permission("marketing:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[CampaignOut]:
    rows = await service.list_campaigns(session, context.organization_id)
    return [_to_campaign_out(r) for r in rows]


@router.post("/campaigns", response_model=CampaignOut, status_code=status.HTTP_201_CREATED)
async def post_campaign(
    payload: CampaignCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("marketing:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> CampaignOut:
    r = await service.create_campaign(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return _to_campaign_out(r)


@router.patch("/campaigns/{campaign_id}/metrics", response_model=CampaignOut)
async def patch_campaign_metrics(
    campaign_id: str,
    payload: CampaignMetricsUpdate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("marketing:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> CampaignOut:
    r = await service.update_campaign_metrics(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        campaign_id=campaign_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return _to_campaign_out(r)


@router.get("/content", response_model=list[ContentItemOut])
async def get_content(
    context: Annotated[OrganizationContext, Depends(require_permission("marketing:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[ContentItemOut]:
    rows = await service.list_content_items(session, context.organization_id)
    return [
        ContentItemOut(
            id=r.id,
            organization_id=r.organization_id,
            campaign_id=r.campaign_id,
            title=r.title,
            content_type=r.content_type,
            publish_date=r.publish_date,
            status=r.status,
        )
        for r in rows
    ]


@router.post("/content", response_model=ContentItemOut, status_code=status.HTTP_201_CREATED)
async def post_content(
    payload: ContentItemCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("marketing:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ContentItemOut:
    r = await service.create_content_item(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return ContentItemOut(
        id=r.id,
        organization_id=r.organization_id,
        campaign_id=r.campaign_id,
        title=r.title,
        content_type=r.content_type,
        publish_date=r.publish_date,
        status=r.status,
    )


@router.get("/assets", response_model=list[MarketingAssetOut])
async def get_assets(
    context: Annotated[OrganizationContext, Depends(require_permission("marketing:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[MarketingAssetOut]:
    rows = await service.list_assets(session, context.organization_id)
    return [
        MarketingAssetOut(
            id=r.id,
            organization_id=r.organization_id,
            campaign_id=r.campaign_id,
            name=r.name,
            asset_type=r.asset_type,
            storage_key=r.storage_key,
        )
        for r in rows
    ]


@router.post("/assets", response_model=MarketingAssetOut, status_code=status.HTTP_201_CREATED)
async def post_asset(
    payload: MarketingAssetCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("marketing:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MarketingAssetOut:
    r = await service.create_asset(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return MarketingAssetOut(
        id=r.id,
        organization_id=r.organization_id,
        campaign_id=r.campaign_id,
        name=r.name,
        asset_type=r.asset_type,
        storage_key=r.storage_key,
    )


@router.get("/emails", response_model=list[EmailCampaignOut])
async def get_emails(
    context: Annotated[OrganizationContext, Depends(require_permission("marketing:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[EmailCampaignOut]:
    rows = await service.list_email_campaigns(session, context.organization_id)
    return [
        EmailCampaignOut(
            id=r.id,
            organization_id=r.organization_id,
            campaign_id=r.campaign_id,
            subject=r.subject,
            recipients_count=r.recipients_count,
            open_rate=float(r.open_rate),
            status=r.status,
        )
        for r in rows
    ]


@router.post("/emails", response_model=EmailCampaignOut, status_code=status.HTTP_201_CREATED)
async def post_email(
    payload: EmailCampaignCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("marketing:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> EmailCampaignOut:
    r = await service.create_email_campaign(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return EmailCampaignOut(
        id=r.id,
        organization_id=r.organization_id,
        campaign_id=r.campaign_id,
        subject=r.subject,
        recipients_count=r.recipients_count,
        open_rate=float(r.open_rate),
        status=r.status,
    )
