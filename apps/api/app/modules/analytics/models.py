from __future__ import annotations

from uuid import uuid4

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.models import Base, JSONVariant, TimestampMixin


class AnalyticsReport(TimestampMixin, Base):
    __tablename__ = "analytics_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    report_type: Mapped[str] = mapped_column(String(48), nullable=False)
    filters_json: Mapped[dict[str, object]] = mapped_column(
        JSONVariant,
        default=dict,
        nullable=False,
    )
    created_by_user_id: Mapped[str] = mapped_column(String(36), nullable=False)
