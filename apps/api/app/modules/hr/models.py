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


class HrEmployee(TimestampMixin, Base):
    __tablename__ = "hr_employees"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_hr_employees_org_id"),
        UniqueConstraint("organization_id", "employee_code", name="uq_hr_employees_org_code"),
        UniqueConstraint("organization_id", "email", name="uq_hr_employees_org_email"),
        ForeignKeyConstraint(
            ["organization_id", "department_id"],
            ["departments.organization_id", "departments.id"],
            ondelete="SET NULL",
            name="fk_hr_employees_org_dept",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    employee_code: Mapped[str] = mapped_column(String(32), nullable=False)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    job_title: Mapped[str] = mapped_column(String(120), nullable=False)
    department_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    employment_type: Mapped[str] = mapped_column(String(32), default="full_time", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    location: Mapped[str] = mapped_column(String(120), default="Remote", nullable=False)
    hire_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)


class HrJobOpening(TimestampMixin, Base):
    __tablename__ = "hr_job_openings"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_hr_openings_org_id"),
        ForeignKeyConstraint(
            ["organization_id", "department_id"],
            ["departments.organization_id", "departments.id"],
            ondelete="SET NULL",
            name="fk_hr_openings_org_dept",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    department_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    headcount_target: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="open", nullable=False)


class HrCandidate(TimestampMixin, Base):
    __tablename__ = "hr_candidates"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "opening_id"],
            ["hr_job_openings.organization_id", "hr_job_openings.id"],
            ondelete="CASCADE",
            name="fk_hr_candidates_org_opening",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    opening_id: Mapped[str] = mapped_column(String(36), nullable=False)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    stage: Mapped[str] = mapped_column(String(32), default="applied", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)


class HrAttendanceRecord(TimestampMixin, Base):
    __tablename__ = "hr_attendance_records"
    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "employee_id",
            "work_date",
            name="uq_hr_attendance_org_emp_date",
        ),
        ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["hr_employees.organization_id", "hr_employees.id"],
            ondelete="CASCADE",
            name="fk_hr_attendance_org_emp",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    employee_id: Mapped[str] = mapped_column(String(36), nullable=False)
    work_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="present", nullable=False)
    hours_worked: Mapped[float] = mapped_column(Numeric(5, 2), default=8.0, nullable=False)


class HrLeaveRequest(TimestampMixin, Base):
    __tablename__ = "hr_leave_requests"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["hr_employees.organization_id", "hr_employees.id"],
            ondelete="CASCADE",
            name="fk_hr_leave_org_emp",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    employee_id: Mapped[str] = mapped_column(String(36), nullable=False)
    leave_type: Mapped[str] = mapped_column(String(32), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    reviewed_by_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)


class HrPayrollRecord(TimestampMixin, Base):
    __tablename__ = "hr_payroll_records"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["hr_employees.organization_id", "hr_employees.id"],
            ondelete="CASCADE",
            name="fk_hr_payroll_org_emp",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    employee_id: Mapped[str] = mapped_column(String(36), nullable=False)
    pay_period: Mapped[str] = mapped_column(String(32), nullable=False)
    gross_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    deductions: Mapped[float] = mapped_column(Numeric(12, 2), default=0.0, nullable=False)
    net_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="USD", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False)


class HrEmployeeDocument(TimestampMixin, Base):
    __tablename__ = "hr_employee_documents"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["hr_employees.organization_id", "hr_employees.id"],
            ondelete="CASCADE",
            name="fk_hr_emp_docs_org_emp",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    employee_id: Mapped[str] = mapped_column(String(36), nullable=False)
    doc_type: Mapped[str] = mapped_column(String(48), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)


class HrPerformanceReview(TimestampMixin, Base):
    __tablename__ = "hr_performance_reviews"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["hr_employees.organization_id", "hr_employees.id"],
            ondelete="CASCADE",
            name="fk_hr_perf_org_emp",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    employee_id: Mapped[str] = mapped_column(String(36), nullable=False)
    review_cycle: Mapped[str] = mapped_column(String(48), nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    reviewer_user_id: Mapped[str] = mapped_column(String(36), nullable=False)
