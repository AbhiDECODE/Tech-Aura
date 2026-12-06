"""Create Finance module tables (AR, AP, vendors, customers, payments, budgets) with RLS.

Revision ID: 0003_finance_module
Revises: 0002_hr_module
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_finance_module"
down_revision: str | None = "0002_hr_module"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

FINANCE_RLS_TABLES = (
    "fin_vendors",
    "fin_customers",
    "fin_invoices",
    "fin_expenses",
    "fin_payments",
    "fin_budgets",
)


def upgrade() -> None:
    op.create_table(
        "fin_vendors",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False, server_default=""),
        sa.Column("payment_terms", sa.String(length=32), nullable=False, server_default="NET30"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_fin_vendors_org_id"),
        sa.UniqueConstraint("organization_id", "code", name="uq_fin_vendors_org_code"),
    )
    op.create_index("ix_fin_vendors_organization_id", "fin_vendors", ["organization_id"])

    op.create_table(
        "fin_customers",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("billing_email", sa.String(length=320), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_fin_customers_org_id"),
        sa.UniqueConstraint("organization_id", "code", name="uq_fin_customers_org_code"),
    )
    op.create_index("ix_fin_customers_organization_id", "fin_customers", ["organization_id"])

    op.create_table(
        "fin_invoices",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("customer_id", sa.String(length=36), nullable=False),
        sa.Column("invoice_number", sa.String(length=48), nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("paid_amount", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("currency", sa.String(length=8), nullable=False, server_default="USD"),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="issued"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_fin_invoices_org_id"),
        sa.UniqueConstraint("organization_id", "invoice_number", name="uq_fin_invoices_org_num"),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id"],
            ["fin_customers.organization_id", "fin_customers.id"],
            ondelete="RESTRICT",
            name="fk_fin_invoices_org_customer",
        ),
    )
    op.create_index("ix_fin_invoices_organization_id", "fin_invoices", ["organization_id"])

    op.create_table(
        "fin_expenses",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("vendor_id", sa.String(length=36), nullable=False),
        sa.Column("department_id", sa.String(length=36), nullable=True),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_fin_expenses_org_id"),
        sa.ForeignKeyConstraint(
            ["organization_id", "vendor_id"],
            ["fin_vendors.organization_id", "fin_vendors.id"],
            ondelete="RESTRICT",
            name="fk_fin_expenses_org_vendor",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "department_id"],
            ["departments.organization_id", "departments.id"],
            ondelete="SET NULL",
            name="fk_fin_expenses_org_dept",
        ),
    )
    op.create_index("ix_fin_expenses_organization_id", "fin_expenses", ["organization_id"])

    op.create_table(
        "fin_payments",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("direction", sa.String(length=16), nullable=False),
        sa.Column("invoice_id", sa.String(length=36), nullable=True),
        sa.Column("expense_id", sa.String(length=36), nullable=True),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("method", sa.String(length=32), nullable=False, server_default="ach"),
        sa.Column("paid_date", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "invoice_id"],
            ["fin_invoices.organization_id", "fin_invoices.id"],
            ondelete="CASCADE",
            name="fk_fin_payments_org_invoice",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "expense_id"],
            ["fin_expenses.organization_id", "fin_expenses.id"],
            ondelete="CASCADE",
            name="fk_fin_payments_org_expense",
        ),
    )
    op.create_index("ix_fin_payments_organization_id", "fin_payments", ["organization_id"])

    op.create_table(
        "fin_budgets",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("department_id", sa.String(length=36), nullable=False),
        sa.Column("fiscal_period", sa.String(length=32), nullable=False),
        sa.Column("allocated_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("spent_amount", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "organization_id",
            "department_id",
            "fiscal_period",
            name="uq_fin_budgets_org_dept_period",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "department_id"],
            ["departments.organization_id", "departments.id"],
            ondelete="CASCADE",
            name="fk_fin_budgets_org_dept",
        ),
    )
    op.create_index("ix_fin_budgets_organization_id", "fin_budgets", ["organization_id"])

    for table in FINANCE_RLS_TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY;")
        op.execute(
            f"""
            CREATE POLICY {table}_org_isolation ON {table}
            USING (
                organization_id = NULLIF(current_setting('app.current_organization_id', true), '')
            )
            WITH CHECK (
                organization_id = NULLIF(current_setting('app.current_organization_id', true), '')
            );
            """
        )


def downgrade() -> None:
    for table in reversed(FINANCE_RLS_TABLES):
        op.execute(f"DROP POLICY IF EXISTS {table}_org_isolation ON {table};")
        op.drop_table(table)
