"""Create Customer Support module tables (tickets, messages, KB, escalations) with RLS.

Revision ID: 0007_support_module
Revises: 0006_operations_module
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007_support_module"
down_revision: str | None = "0006_operations_module"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SUPPORT_RLS_TABLES = (
    "sup_tickets",
    "sup_ticket_messages",
    "sup_kb_articles",
    "sup_escalations",
)


def upgrade() -> None:
    op.create_table(
        "sup_tickets",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("ticket_number", sa.String(length=32), nullable=False),
        sa.Column("customer_email", sa.String(length=320), nullable=False),
        sa.Column("subject", sa.String(length=200), nullable=False),
        sa.Column("priority", sa.String(length=24), nullable=False, server_default="normal"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="open"),
        sa.Column("sla_due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("first_responded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_sup_tickets_org_id"),
        sa.UniqueConstraint("organization_id", "ticket_number", name="uq_sup_tickets_org_num"),
    )
    op.create_index("ix_sup_tickets_organization_id", "sup_tickets", ["organization_id"])

    op.create_table(
        "sup_ticket_messages",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("ticket_id", sa.String(length=36), nullable=False),
        sa.Column("sender_type", sa.String(length=24), nullable=False),
        sa.Column("sender_user_id", sa.String(length=36), nullable=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "ticket_id"],
            ["sup_tickets.organization_id", "sup_tickets.id"],
            ondelete="CASCADE",
            name="fk_sup_messages_org_ticket",
        ),
    )
    op.create_index(
        "ix_sup_ticket_messages_organization_id",
        "sup_ticket_messages",
        ["organization_id"],
    )

    op.create_table(
        "sup_kb_articles",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "slug", name="uq_sup_kb_org_slug"),
    )
    op.create_index("ix_sup_kb_articles_organization_id", "sup_kb_articles", ["organization_id"])

    op.create_table(
        "sup_escalations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("ticket_id", sa.String(length=36), nullable=False),
        sa.Column("severity", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("escalated_by_user_id", sa.String(length=36), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="open"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "ticket_id"],
            ["sup_tickets.organization_id", "sup_tickets.id"],
            ondelete="CASCADE",
            name="fk_sup_esc_org_ticket",
        ),
    )
    op.create_index("ix_sup_escalations_organization_id", "sup_escalations", ["organization_id"])

    for table in SUPPORT_RLS_TABLES:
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
    for table in reversed(SUPPORT_RLS_TABLES):
        op.execute(f"DROP POLICY IF EXISTS {table}_org_isolation ON {table};")
        op.drop_table(table)
