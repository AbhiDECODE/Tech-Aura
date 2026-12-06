"""Create HR Management module tables with composite org FKs and RLS policies.

Revision ID: 0002_hr_module
Revises: 0001_organization_foundation
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_hr_module"
down_revision: str | None = "0001_organization_foundation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

HR_RLS_TABLES = (
    "hr_employees",
    "hr_job_openings",
    "hr_candidates",
    "hr_attendance_records",
    "hr_leave_requests",
    "hr_payroll_records",
    "hr_employee_documents",
    "hr_performance_reviews",
)


def upgrade() -> None:
    op.create_table(
        "hr_employees",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("employee_code", sa.String(length=32), nullable=False),
        sa.Column("full_name", sa.String(length=160), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("job_title", sa.String(length=120), nullable=False),
        sa.Column("department_id", sa.String(length=36), nullable=True),
        sa.Column("employment_type", sa.String(length=32), nullable=False, server_default="full_time"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="active"),
        sa.Column("location", sa.String(length=120), nullable=False, server_default="Remote"),
        sa.Column("hire_date", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_hr_employees_org_id"),
        sa.UniqueConstraint("organization_id", "employee_code", name="uq_hr_employees_org_code"),
        sa.UniqueConstraint("organization_id", "email", name="uq_hr_employees_org_email"),
        sa.ForeignKeyConstraint(
            ["organization_id", "department_id"],
            ["departments.organization_id", "departments.id"],
            ondelete="SET NULL",
            name="fk_hr_employees_org_dept",
        ),
    )
    op.create_index("ix_hr_employees_organization_id", "hr_employees", ["organization_id"])

    op.create_table(
        "hr_job_openings",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("department_id", sa.String(length=36), nullable=True),
        sa.Column("headcount_target", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="open"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "id", name="uq_hr_openings_org_id"),
        sa.ForeignKeyConstraint(
            ["organization_id", "department_id"],
            ["departments.organization_id", "departments.id"],
            ondelete="SET NULL",
            name="fk_hr_openings_org_dept",
        ),
    )
    op.create_index("ix_hr_job_openings_organization_id", "hr_job_openings", ["organization_id"])

    op.create_table(
        "hr_candidates",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("opening_id", sa.String(length=36), nullable=False),
        sa.Column("full_name", sa.String(length=160), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("stage", sa.String(length=32), nullable=False, server_default="applied"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "opening_id"],
            ["hr_job_openings.organization_id", "hr_job_openings.id"],
            ondelete="CASCADE",
            name="fk_hr_candidates_org_opening",
        ),
    )
    op.create_index("ix_hr_candidates_organization_id", "hr_candidates", ["organization_id"])

    op.create_table(
        "hr_attendance_records",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("employee_id", sa.String(length=36), nullable=False),
        sa.Column("work_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="present"),
        sa.Column("hours_worked", sa.Numeric(5, 2), nullable=False, server_default="8.0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "organization_id",
            "employee_id",
            "work_date",
            name="uq_hr_attendance_org_emp_date",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["hr_employees.organization_id", "hr_employees.id"],
            ondelete="CASCADE",
            name="fk_hr_attendance_org_emp",
        ),
    )
    op.create_index(
        "ix_hr_attendance_records_organization_id",
        "hr_attendance_records",
        ["organization_id"],
    )

    op.create_table(
        "hr_leave_requests",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("employee_id", sa.String(length=36), nullable=False),
        sa.Column("leave_type", sa.String(length=32), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("reviewed_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["hr_employees.organization_id", "hr_employees.id"],
            ondelete="CASCADE",
            name="fk_hr_leave_org_emp",
        ),
    )
    op.create_index("ix_hr_leave_requests_organization_id", "hr_leave_requests", ["organization_id"])

    op.create_table(
        "hr_payroll_records",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("employee_id", sa.String(length=36), nullable=False),
        sa.Column("pay_period", sa.String(length=32), nullable=False),
        sa.Column("gross_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("deductions", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("net_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("currency", sa.String(length=8), nullable=False, server_default="USD"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["hr_employees.organization_id", "hr_employees.id"],
            ondelete="CASCADE",
            name="fk_hr_payroll_org_emp",
        ),
    )
    op.create_index("ix_hr_payroll_records_organization_id", "hr_payroll_records", ["organization_id"])

    op.create_table(
        "hr_employee_documents",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("employee_id", sa.String(length=36), nullable=False),
        sa.Column("doc_type", sa.String(length=48), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["hr_employees.organization_id", "hr_employees.id"],
            ondelete="CASCADE",
            name="fk_hr_emp_docs_org_emp",
        ),
    )
    op.create_index(
        "ix_hr_employee_documents_organization_id",
        "hr_employee_documents",
        ["organization_id"],
    )

    op.create_table(
        "hr_performance_reviews",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "organization_id",
            sa.String(length=36),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("employee_id", sa.String(length=36), nullable=False),
        sa.Column("review_cycle", sa.String(length=48), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("reviewer_user_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["hr_employees.organization_id", "hr_employees.id"],
            ondelete="CASCADE",
            name="fk_hr_perf_org_emp",
        ),
    )
    op.create_index(
        "ix_hr_performance_reviews_organization_id",
        "hr_performance_reviews",
        ["organization_id"],
    )

    for table in HR_RLS_TABLES:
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
    for table in reversed(HR_RLS_TABLES):
        op.execute(f"DROP POLICY IF EXISTS {table}_org_isolation ON {table};")
        op.drop_table(table)
