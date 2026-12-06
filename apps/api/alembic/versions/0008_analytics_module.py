"""Create Analytics module reports table with RLS policy.

Revision ID: 0008_analytics_module
Revises: 0007_support_module
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0008_analytics_module"
down_revision: str | None = "0007_support_module"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "analytics_reports",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("report_type", sa.String(length=48), nullable=False),
        sa.Column(
            "filters_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column("created_by_user_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_analytics_reports_organization_id", "analytics_reports", ["organization_id"])

    op.execute("ALTER TABLE analytics_reports ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE analytics_reports FORCE ROW LEVEL SECURITY;")
    op.execute(
        """
        CREATE POLICY analytics_reports_org_isolation ON analytics_reports
        USING (
            organization_id = NULLIF(current_setting('app.current_organization_id', true), '')
        )
        WITH CHECK (
            organization_id = NULLIF(current_setting('app.current_organization_id', true), '')
        );
        """
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS analytics_reports_org_isolation ON analytics_reports;")
    op.drop_table("analytics_reports")
