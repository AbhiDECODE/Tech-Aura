from __future__ import annotations

from datetime import date, datetime
from uuid import uuid4

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.models import Base, JSONVariant, TimestampMixin, utc_now


class CrmLead(TimestampMixin, Base):
    __tablename__ = "crm_leads"
    __table_args__ = (UniqueConstraint("organization_id", "id", name="uq_crm_leads_org_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    company_name: Mapped[str] = mapped_column(String(160), nullable=False)
    contact_name: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    source: Mapped[str] = mapped_column(String(64), default="inbound", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="new", nullable=False)


class CrmContact(TimestampMixin, Base):
    __tablename__ = "crm_contacts"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_crm_contacts_org_id"),
        UniqueConstraint("organization_id", "email", name="uq_crm_contacts_org_email"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    account_name: Mapped[str] = mapped_column(String(160), nullable=False)
    phone: Mapped[str] = mapped_column(String(48), default="", nullable=False)
    title: Mapped[str] = mapped_column(String(120), default="", nullable=False)


class CrmPipeline(TimestampMixin, Base):
    __tablename__ = "crm_pipelines"
    __table_args__ = (UniqueConstraint("organization_id", "id", name="uq_crm_pipelines_org_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    stages_json: Mapped[list[str]] = mapped_column(JSONVariant, default=list, nullable=False)


class CrmDeal(TimestampMixin, Base):
    __tablename__ = "crm_deals"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_crm_deals_org_id"),
        ForeignKeyConstraint(
            ["organization_id", "pipeline_id"],
            ["crm_pipelines.organization_id", "crm_pipelines.id"],
            ondelete="RESTRICT",
            name="fk_crm_deals_org_pipeline",
        ),
        ForeignKeyConstraint(
            ["organization_id", "contact_id"],
            ["crm_contacts.organization_id", "crm_contacts.id"],
            ondelete="SET NULL",
            name="fk_crm_deals_org_contact",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    pipeline_id: Mapped[str] = mapped_column(String(36), nullable=False)
    contact_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    account_name: Mapped[str] = mapped_column(String(160), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    stage: Mapped[str] = mapped_column(String(48), nullable=False)
    value: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    probability: Mapped[int] = mapped_column(Integer, default=40, nullable=False)
    owner_user_id: Mapped[str] = mapped_column(String(36), nullable=False)


class CrmFollowUp(TimestampMixin, Base):
    __tablename__ = "crm_follow_ups"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "deal_id"],
            ["crm_deals.organization_id", "crm_deals.id"],
            ondelete="CASCADE",
            name="fk_crm_followups_org_deal",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    deal_id: Mapped[str] = mapped_column(String(36), nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="open", nullable=False)


class CrmQuotation(TimestampMixin, Base):
    __tablename__ = "crm_quotations"
    __table_args__ = (
        UniqueConstraint("organization_id", "quote_number", name="uq_crm_quotes_org_num"),
        ForeignKeyConstraint(
            ["organization_id", "deal_id"],
            ["crm_deals.organization_id", "crm_deals.id"],
            ondelete="CASCADE",
            name="fk_crm_quotes_org_deal",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    deal_id: Mapped[str] = mapped_column(String(36), nullable=False)
    quote_number: Mapped[str] = mapped_column(String(48), nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    valid_until: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False)


class CrmInteraction(Base):
    __tablename__ = "crm_interactions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "deal_id"],
            ["crm_deals.organization_id", "crm_deals.id"],
            ondelete="CASCADE",
            name="fk_crm_interactions_org_deal",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    deal_id: Mapped[str] = mapped_column(String(36), nullable=False)
    channel: Mapped[str] = mapped_column(String(32), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    actor_user_id: Mapped[str] = mapped_column(String(36), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
