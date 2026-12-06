from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class CampaignCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    channel: Literal["linkedin", "search", "webinars", "email", "lifecycle"]
    budget: float = Field(gt=0)
    status: Literal["draft", "active", "paused", "completed"] = "active"


class CampaignMetricsUpdate(BaseModel):
    spend: float = Field(ge=0)
    impressions: int = Field(ge=0)
    clicks: int = Field(ge=0)
    leads_generated: int = Field(ge=0)


class CampaignOut(BaseModel):
    id: str
    organization_id: str
    name: str
    channel: str
    budget: float
    spend: float
    leads_generated: int
    impressions: int
    clicks: int
    ctr_percent: float
    status: str


class ContentItemCreate(BaseModel):
    campaign_id: str | None = None
    title: str = Field(min_length=2, max_length=180)
    content_type: Literal["blog", "webinar", "whitepaper", "video", "social"]
    publish_date: date


class ContentItemOut(BaseModel):
    id: str
    organization_id: str
    campaign_id: str | None
    title: str
    content_type: str
    publish_date: date
    status: str


class MarketingAssetCreate(BaseModel):
    campaign_id: str | None = None
    name: str = Field(min_length=2, max_length=160)
    asset_type: Literal["image", "video", "pdf", "deck"]
    object_path: str = Field(min_length=3, max_length=300)


class MarketingAssetOut(BaseModel):
    id: str
    organization_id: str
    campaign_id: str | None
    name: str
    asset_type: str
    storage_key: str


class EmailCampaignCreate(BaseModel):
    campaign_id: str
    subject: str = Field(min_length=3, max_length=200)
    body_preview: str = Field(default="", max_length=2000)
    recipients_count: int = Field(ge=1, le=500000)


class EmailCampaignOut(BaseModel):
    id: str
    organization_id: str
    campaign_id: str
    subject: str
    recipients_count: int
    open_rate: float
    status: str
