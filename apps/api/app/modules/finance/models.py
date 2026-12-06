from __future__ import annotations

from datetime import date
from uuid import uuid4

from sqlalchemy import (
    Date,
    ForeignKey,
    ForeignKeyConstraint,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.models import Base, TimestampMixin


class FinVendor(TimestampMixin, Base):
    __tablename__ = "fin_vendors"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_fin_vendors_org_id"),
        UniqueConstraint("organization_id", "code", name="uq_fin_vendors_org_code"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[str] = mapped_column(String(320), default="", nullable=False)
    payment_terms: Mapped[str] = mapped_column(String(32), default="NET30", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)


class FinCustomer(TimestampMixin, Base):
    __tablename__ = "fin_customers"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_fin_customers_org_id"),
        UniqueConstraint("organization_id", "code", name="uq_fin_customers_org_code"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    billing_email: Mapped[str] = mapped_column(String(320), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)


class FinInvoice(TimestampMixin, Base):
    __tablename__ = "fin_invoices"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_fin_invoices_org_id"),
        UniqueConstraint("organization_id", "invoice_number", name="uq_fin_invoices_org_num"),
        ForeignKeyConstraint(
            ["organization_id", "customer_id"],
            ["fin_customers.organization_id", "fin_customers.id"],
            ondelete="RESTRICT",
            name="fk_fin_invoices_org_customer",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    customer_id: Mapped[str] = mapped_column(String(36), nullable=False)
    invoice_number: Mapped[str] = mapped_column(String(48), nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    paid_amount: Mapped[float] = mapped_column(Numeric(14, 2), default=0.0, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="USD", nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="issued", nullable=False)


class FinExpense(TimestampMixin, Base):
    __tablename__ = "fin_expenses"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_fin_expenses_org_id"),
        ForeignKeyConstraint(
            ["organization_id", "vendor_id"],
            ["fin_vendors.organization_id", "fin_vendors.id"],
            ondelete="RESTRICT",
            name="fk_fin_expenses_org_vendor",
        ),
        ForeignKeyConstraint(
            ["organization_id", "department_id"],
            ["departments.organization_id", "departments.id"],
            ondelete="SET NULL",
            name="fk_fin_expenses_org_dept",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    vendor_id: Mapped[str] = mapped_column(String(36), nullable=False)
    department_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)


class FinPayment(TimestampMixin, Base):
    __tablename__ = "fin_payments"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "invoice_id"],
            ["fin_invoices.organization_id", "fin_invoices.id"],
            ondelete="CASCADE",
            name="fk_fin_payments_org_invoice",
        ),
        ForeignKeyConstraint(
            ["organization_id", "expense_id"],
            ["fin_expenses.organization_id", "fin_expenses.id"],
            ondelete="CASCADE",
            name="fk_fin_payments_org_expense",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    direction: Mapped[str] = mapped_column(String(16), nullable=False)  # inflow | outflow
    invoice_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    expense_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    method: Mapped[str] = mapped_column(String(32), default="ach", nullable=False)
    paid_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)


class FinBudget(TimestampMixin, Base):
    __tablename__ = "fin_budgets"
    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "department_id",
            "fiscal_period",
            name="uq_fin_budgets_org_dept_period",
        ),
        ForeignKeyConstraint(
            ["organization_id", "department_id"],
            ["departments.organization_id", "departments.id"],
            ondelete="CASCADE",
            name="fk_fin_budgets_org_dept",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    department_id: Mapped[str] = mapped_column(String(36), nullable=False)
    fiscal_period: Mapped[str] = mapped_column(String(32), nullable=False)
    allocated_amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    spent_amount: Mapped[float] = mapped_column(Numeric(14, 2), default=0.0, nullable=False)
