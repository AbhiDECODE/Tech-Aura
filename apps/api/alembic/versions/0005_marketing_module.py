"""Create Marketing module tables with composite org FKs and RLS policies.

Revision ID: 0005_marketing_module
Revises: 0004_crm_module
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_marketing_module"
down_revision: str | None = "0004_crm_module"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

MKT_RLS_TABLES = (
    "mkt_campaigns",
    "mkt_content_items",
    "mkt_assets",
    "mkt_email_campaigns",
)


def upgrade() -> None:
    op.create_table(
        "mkt_campaigns",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("channel", sa.String(length=48), nullable=False),
        sa.Column("budget", sa.Numeric(14, 2), nullable=False),
        sa.Column("spend", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("leads_generated", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("impressions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("clicks", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_mkt_campaigns_org_id"),
    )
    op.create_index("ix_mkt_campaigns_organization_id", "mkt_campaigns", ["organization_id"])

    op.create_table(
        "mkt_content_items",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("campaign_id", sa.String(length=36), nullable=True),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("content_type", sa.String(length=48), nullable=False),
        sa.Column("publish_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="planned"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "campaign_id"],
            ["mkt_campaigns.organization_id", "mkt_campaigns.id"],
            ondelete="SET NULL",
            name="fk_mkt_content_org_campaign",
        ),
    )
    op.create_index("ix_mkt_content_items_organization_id", "mkt_content_items", ["organization_id"])

    op.create_table(
        "mkt_assets",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("campaign_id", sa.String(length=36), nullable=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("asset_type", sa.String(length=48), nullable=False),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "campaign_id"],
            ["mkt_campaigns.organization_id", "mkt_campaigns.id"],
            ondelete="SET NULL",
            name="fk_mkt_assets_org_campaign",
        ),
    )
    op.create_index("ix_mkt_assets_organization_id", "mkt_assets", ["organization_id"])

    op.create_table(
        "mkt_email_campaigns",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("campaign_id", sa.String(length=36), nullable=False),
        sa.Column("subject", sa.String(length=200), nullable=False),
        sa.Column("body_preview", sa.Text(), nullable=False, server_default=""),
        sa.Column("recipients_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("open_rate", sa.Numeric(5, 2), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="scheduled"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "campaign_id"],
            ["mkt_campaigns.organization_id", "mkt_campaigns.id"],
            ondelete="CASCADE",
            name="fk_mkt_email_org_campaign",
        ),
    )
    op.create_index(
        "ix_mkt_email_campaigns_organization_id",
        "mkt_email_campaigns",
        ["organization_id"],
    )

    for table in MKT_RLS_TABLES:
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
    for table in reversed(MKT_RLS_TABLES):
        op.execute(f"DROP POLICY IF EXISTS {table}_org_isolation ON {table};")
        op.drop_table(table)
