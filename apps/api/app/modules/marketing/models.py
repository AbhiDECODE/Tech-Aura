from __future__ import annotations

from datetime import date
from uuid import uuid4

from sqlalchemy import (
    Date,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.models import Base, TimestampMixin


class MktCampaign(TimestampMixin, Base):
    __tablename__ = "mkt_campaigns"
    __table_args__ = (UniqueConstraint("organization_id", "id", name="uq_mkt_campaigns_org_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    channel: Mapped[str] = mapped_column(String(48), nullable=False)
    budget: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    spend: Mapped[float] = mapped_column(Numeric(14, 2), default=0.0, nullable=False)
    leads_generated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    impressions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    clicks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False)


class MktContentItem(TimestampMixin, Base):
    __tablename__ = "mkt_content_items"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "campaign_id"],
            ["mkt_campaigns.organization_id", "mkt_campaigns.id"],
            ondelete="SET NULL",
            name="fk_mkt_content_org_campaign",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    campaign_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    content_type: Mapped[str] = mapped_column(String(48), nullable=False)
    publish_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="planned", nullable=False)


class MktAsset(TimestampMixin, Base):
    __tablename__ = "mkt_assets"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "campaign_id"],
            ["mkt_campaigns.organization_id", "mkt_campaigns.id"],
            ondelete="SET NULL",
            name="fk_mkt_assets_org_campaign",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    campaign_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    asset_type: Mapped[str] = mapped_column(String(48), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)


class MktEmailCampaign(TimestampMixin, Base):
    __tablename__ = "mkt_email_campaigns"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "campaign_id"],
            ["mkt_campaigns.organization_id", "mkt_campaigns.id"],
            ondelete="CASCADE",
            name="fk_mkt_email_org_campaign",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    campaign_id: Mapped[str] = mapped_column(String(36), nullable=False)
    subject: Mapped[str] = mapped_column(String(200), nullable=False)
    body_preview: Mapped[str] = mapped_column(Text, default="", nullable=False)
    recipients_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    open_rate: Mapped[float] = mapped_column(Numeric(5, 2), default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="scheduled", nullable=False)
