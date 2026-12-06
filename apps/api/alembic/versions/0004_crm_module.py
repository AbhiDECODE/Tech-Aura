"""Create CRM module tables with composite org FKs and RLS policies.

Revision ID: 0004_crm_module
Revises: 0003_finance_module
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004_crm_module"
down_revision: str | None = "0003_finance_module"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CRM_RLS_TABLES = (
    "crm_leads",
    "crm_contacts",
    "crm_pipelines",
    "crm_deals",
    "crm_follow_ups",
    "crm_quotations",
    "crm_interactions",
)


def upgrade() -> None:
    op.create_table(
        "crm_leads",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("company_name", sa.String(length=160), nullable=False),
        sa.Column("contact_name", sa.String(length=160), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("source", sa.String(length=64), nullable=False, server_default="inbound"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="new"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_crm_leads_org_id"),
    )
    op.create_index("ix_crm_leads_organization_id", "crm_leads", ["organization_id"])

    op.create_table(
        "crm_contacts",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("full_name", sa.String(length=160), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("account_name", sa.String(length=160), nullable=False),
        sa.Column("phone", sa.String(length=48), nullable=False, server_default=""),
        sa.Column("title", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_crm_contacts_org_id"),
        sa.UniqueConstraint("organization_id", "email", name="uq_crm_contacts_org_email"),
    )
    op.create_index("ix_crm_contacts_organization_id", "crm_contacts", ["organization_id"])

    op.create_table(
        "crm_pipelines",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column(
            "stages_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="[]",
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_crm_pipelines_org_id"),
    )
    op.create_index("ix_crm_pipelines_organization_id", "crm_pipelines", ["organization_id"])

    op.create_table(
        "crm_deals",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("pipeline_id", sa.String(length=36), nullable=False),
        sa.Column("contact_id", sa.String(length=36), nullable=True),
        sa.Column("account_name", sa.String(length=160), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("stage", sa.String(length=48), nullable=False),
        sa.Column("value", sa.Numeric(14, 2), nullable=False),
        sa.Column("probability", sa.Integer(), nullable=False, server_default="40"),
        sa.Column("owner_user_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_crm_deals_org_id"),
        sa.ForeignKeyConstraint(
            ["organization_id", "pipeline_id"],
            ["crm_pipelines.organization_id", "crm_pipelines.id"],
            ondelete="RESTRICT",
            name="fk_crm_deals_org_pipeline",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "contact_id"],
            ["crm_contacts.organization_id", "crm_contacts.id"],
            ondelete="SET NULL",
            name="fk_crm_deals_org_contact",
        ),
    )
    op.create_index("ix_crm_deals_organization_id", "crm_deals", ["organization_id"])

    op.create_table(
        "crm_follow_ups",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("deal_id", sa.String(length=36), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("note", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="open"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "deal_id"],
            ["crm_deals.organization_id", "crm_deals.id"],
            ondelete="CASCADE",
            name="fk_crm_followups_org_deal",
        ),
    )
    op.create_index("ix_crm_follow_ups_organization_id", "crm_follow_ups", ["organization_id"])

    op.create_table(
        "crm_quotations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("deal_id", sa.String(length=36), nullable=False),
        sa.Column("quote_number", sa.String(length=48), nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("valid_until", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "quote_number", name="uq_crm_quotes_org_num"),
        sa.ForeignKeyConstraint(
            ["organization_id", "deal_id"],
            ["crm_deals.organization_id", "crm_deals.id"],
            ondelete="CASCADE",
            name="fk_crm_quotes_org_deal",
        ),
    )
    op.create_index("ix_crm_quotations_organization_id", "crm_quotations", ["organization_id"])

    op.create_table(
        "crm_interactions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("deal_id", sa.String(length=36), nullable=False),
        sa.Column("channel", sa.String(length=32), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("actor_user_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "deal_id"],
            ["crm_deals.organization_id", "crm_deals.id"],
            ondelete="CASCADE",
            name="fk_crm_interactions_org_deal",
        ),
    )
    op.create_index("ix_crm_interactions_organization_id", "crm_interactions", ["organization_id"])

    for table in CRM_RLS_TABLES:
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
    for table in reversed(CRM_RLS_TABLES):
        op.execute(f"DROP POLICY IF EXISTS {table}_org_isolation ON {table};")
        op.drop_table(table)
