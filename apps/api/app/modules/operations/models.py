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


class OpsProject(TimestampMixin, Base):
    __tablename__ = "ops_projects"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_ops_projects_org_id"),
        ForeignKeyConstraint(
            ["organization_id", "department_id"],
            ["departments.organization_id", "departments.id"],
            ondelete="SET NULL",
            name="fk_ops_projects_org_dept",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    department_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    owner_user_id: Mapped[str] = mapped_column(String(36), nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)


class OpsMilestone(TimestampMixin, Base):
    __tablename__ = "ops_milestones"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_ops_milestones_org_id"),
        ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["ops_projects.organization_id", "ops_projects.id"],
            ondelete="CASCADE",
            name="fk_ops_milestones_org_project",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    project_id: Mapped[str] = mapped_column(String(36), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="open", nullable=False)


class OpsTask(TimestampMixin, Base):
    __tablename__ = "ops_tasks"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["ops_projects.organization_id", "ops_projects.id"],
            ondelete="CASCADE",
            name="fk_ops_tasks_org_project",
        ),
        ForeignKeyConstraint(
            ["organization_id", "milestone_id"],
            ["ops_milestones.organization_id", "ops_milestones.id"],
            ondelete="SET NULL",
            name="fk_ops_tasks_org_milestone",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    project_id: Mapped[str] = mapped_column(String(36), nullable=False)
    milestone_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    assignee_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    estimated_hours: Mapped[float] = mapped_column(Numeric(6, 2), default=4.0, nullable=False)
    priority: Mapped[str] = mapped_column(String(24), default="medium", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="todo", nullable=False)


class OpsTeamAssignment(TimestampMixin, Base):
    __tablename__ = "ops_team_assignments"
    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "project_id",
            "user_id",
            name="uq_ops_assign_org_proj_user",
        ),
        ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["ops_projects.organization_id", "ops_projects.id"],
            ondelete="CASCADE",
            name="fk_ops_assign_org_project",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    project_id: Mapped[str] = mapped_column(String(36), nullable=False)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    allocation_percent: Mapped[int] = mapped_column(Integer, default=50, nullable=False)


class OpsApproval(TimestampMixin, Base):
    __tablename__ = "ops_approvals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    module: Mapped[str] = mapped_column(String(48), nullable=False)
    requested_by_user_id: Mapped[str] = mapped_column(String(36), nullable=False)
    decided_by_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    risk_level: Mapped[str] = mapped_column(String(24), default="medium", nullable=False)
    decision_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
