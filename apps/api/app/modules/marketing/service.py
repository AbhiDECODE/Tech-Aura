from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import DomainValidationError
from app.core.module_helpers import get_org_record_or_404
from app.core.storage import SupabaseStorageClient
from app.modules.marketing.models import (
    MktAsset,
    MktCampaign,
    MktContentItem,
    MktEmailCampaign,
)
from app.modules.marketing.schemas import (
    CampaignCreate,
    CampaignMetricsUpdate,
    ContentItemCreate,
    EmailCampaignCreate,
    MarketingAssetCreate,
)
from app.services.audit_service import record_audit_event


async def list_campaigns(session: AsyncSession, organization_id: str) -> list[MktCampaign]:
    stmt = (
        select(MktCampaign)
        .where(MktCampaign.organization_id == organization_id)
        .order_by(desc(MktCampaign.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_campaign(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: CampaignCreate,
    ip_address: str | None = None,
) -> MktCampaign:
    campaign = MktCampaign(
        organization_id=organization_id,
        name=payload.name.strip(),
        channel=payload.channel,
        budget=payload.budget,
        status=payload.status,
    )
    session.add(campaign)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="marketing.campaign.created",
        resource_type="mkt_campaign",
        resource_id=campaign.id,
        ip_address=ip_address,
        metadata={"channel": campaign.channel, "budget": payload.budget},
    )
    return campaign


async def update_campaign_metrics(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    campaign_id: str,
    payload: CampaignMetricsUpdate,
    ip_address: str | None = None,
) -> MktCampaign:
    if payload.clicks > payload.impressions:
        raise DomainValidationError("Clicks cannot exceed impressions.")
    camp = await get_org_record_or_404(
        session,
        MktCampaign,
        organization_id=organization_id,
        record_id=campaign_id,
        entity_name="Campaign",
    )
    camp.spend = payload.spend
    camp.impressions = payload.impressions
    camp.clicks = payload.clicks
    camp.leads_generated = payload.leads_generated
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="marketing.campaign.metrics_updated",
        resource_type="mkt_campaign",
        resource_id=camp.id,
        ip_address=ip_address,
    )
    return camp


async def list_content_items(session: AsyncSession, organization_id: str) -> list[MktContentItem]:
    stmt = (
        select(MktContentItem)
        .where(MktContentItem.organization_id == organization_id)
        .order_by(MktContentItem.publish_date.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_content_item(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: ContentItemCreate,
    ip_address: str | None = None,
) -> MktContentItem:
    if payload.campaign_id is not None:
        await get_org_record_or_404(
            session,
            MktCampaign,
            organization_id=organization_id,
            record_id=payload.campaign_id,
            entity_name="Campaign",
        )
    item = MktContentItem(
        organization_id=organization_id,
        campaign_id=payload.campaign_id,
        title=payload.title.strip(),
        content_type=payload.content_type,
        publish_date=payload.publish_date,
    )
    session.add(item)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="marketing.content.planned",
        resource_type="mkt_content_item",
        resource_id=item.id,
        ip_address=ip_address,
    )
    return item


async def list_assets(session: AsyncSession, organization_id: str) -> list[MktAsset]:
    stmt = (
        select(MktAsset)
        .where(MktAsset.organization_id == organization_id)
        .order_by(desc(MktAsset.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_asset(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: MarketingAssetCreate,
    ip_address: str | None = None,
) -> MktAsset:
    if payload.campaign_id is not None:
        await get_org_record_or_404(
            session,
            MktCampaign,
            organization_id=organization_id,
            record_id=payload.campaign_id,
            entity_name="Campaign",
        )
    storage = SupabaseStorageClient(get_settings())
    key = storage.organization_object_key(organization_id, f"marketing/{payload.object_path}")
    asset = MktAsset(
        organization_id=organization_id,
        campaign_id=payload.campaign_id,
        name=payload.name.strip(),
        asset_type=payload.asset_type,
        storage_key=key,
    )
    session.add(asset)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="marketing.asset.registered",
        resource_type="mkt_asset",
        resource_id=asset.id,
        ip_address=ip_address,
    )
    return asset


async def list_email_campaigns(
    session: AsyncSession,
    organization_id: str,
) -> list[MktEmailCampaign]:
    stmt = (
        select(MktEmailCampaign)
        .where(MktEmailCampaign.organization_id == organization_id)
        .order_by(desc(MktEmailCampaign.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_email_campaign(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: EmailCampaignCreate,
    ip_address: str | None = None,
) -> MktEmailCampaign:
    await get_org_record_or_404(
        session,
        MktCampaign,
        organization_id=organization_id,
        record_id=payload.campaign_id,
        entity_name="Campaign",
    )
    email_camp = MktEmailCampaign(
        organization_id=organization_id,
        campaign_id=payload.campaign_id,
        subject=payload.subject.strip(),
        body_preview=payload.body_preview.strip(),
        recipients_count=payload.recipients_count,
    )
    session.add(email_camp)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="marketing.email_campaign.created",
        resource_type="mkt_email_campaign",
        resource_id=email_camp.id,
        ip_address=ip_address,
    )
    return email_camp
