"""Create Operations module tables (projects, milestones, tasks, assignments, approvals) with RLS.

Revision ID: 0006_operations_module
Revises: 0005_marketing_module
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006_operations_module"
down_revision: str | None = "0005_marketing_module"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OPS_RLS_TABLES = (
    "ops_projects",
    "ops_milestones",
    "ops_tasks",
    "ops_team_assignments",
    "ops_approvals",
)


def upgrade() -> None:
    op.create_table(
        "ops_projects",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("department_id", sa.String(length=36), nullable=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("owner_user_id", sa.String(length=36), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_ops_projects_org_id"),
        sa.ForeignKeyConstraint(
            ["organization_id", "department_id"],
            ["departments.organization_id", "departments.id"],
            ondelete="SET NULL",
            name="fk_ops_projects_org_dept",
        ),
    )
    op.create_index("ix_ops_projects_organization_id", "ops_projects", ["organization_id"])

    op.create_table(
        "ops_milestones",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("project_id", sa.String(length=36), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="open"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_ops_milestones_org_id"),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["ops_projects.organization_id", "ops_projects.id"],
            ondelete="CASCADE",
            name="fk_ops_milestones_org_project",
        ),
    )
    op.create_index("ix_ops_milestones_organization_id", "ops_milestones", ["organization_id"])

    op.create_table(
        "ops_tasks",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("project_id", sa.String(length=36), nullable=False),
        sa.Column("milestone_id", sa.String(length=36), nullable=True),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("assignee_user_id", sa.String(length=36), nullable=True),
        sa.Column("estimated_hours", sa.Numeric(6, 2), nullable=False, server_default="4.0"),
        sa.Column("priority", sa.String(length=24), nullable=False, server_default="medium"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="todo"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["ops_projects.organization_id", "ops_projects.id"],
            ondelete="CASCADE",
            name="fk_ops_tasks_org_project",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "milestone_id"],
            ["ops_milestones.organization_id", "ops_milestones.id"],
            ondelete="SET NULL",
            name="fk_ops_tasks_org_milestone",
        ),
    )
    op.create_index("ix_ops_tasks_organization_id", "ops_tasks", ["organization_id"])

    op.create_table(
        "ops_team_assignments",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("project_id", sa.String(length=36), nullable=False),
        sa.Column(
            "user_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("allocation_percent", sa.Integer(), nullable=False, server_default="50"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "organization_id",
            "project_id",
            "user_id",
            name="uq_ops_assign_org_proj_user",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["ops_projects.organization_id", "ops_projects.id"],
            ondelete="CASCADE",
            name="fk_ops_assign_org_project",
        ),
    )
    op.create_index(
        "ix_ops_team_assignments_organization_id",
        "ops_team_assignments",
        ["organization_id"],
    )

    op.create_table(
        "ops_approvals",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("module", sa.String(length=48), nullable=False),
        sa.Column("requested_by_user_id", sa.String(length=36), nullable=False),
        sa.Column("decided_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("risk_level", sa.String(length=24), nullable=False, server_default="medium"),
        sa.Column("decision_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ops_approvals_organization_id", "ops_approvals", ["organization_id"])

    for table in OPS_RLS_TABLES:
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
    for table in reversed(OPS_RLS_TABLES):
        op.execute(f"DROP POLICY IF EXISTS {table}_org_isolation ON {table};")
        op.drop_table(table)
