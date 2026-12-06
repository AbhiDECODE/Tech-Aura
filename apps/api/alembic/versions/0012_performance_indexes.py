"""Add composite multi-tenant performance indexes across hot query paths.

Revision ID: 0012_performance_indexes
Revises: 0011_integration_hub
Create Date: 2026-12-06
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0012_performance_indexes"
down_revision: str | None = "0011_integration_hub"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

COMPOSITE_INDEXES: tuple[tuple[str, str, list[str]], ...] = (
    ("ix_audit_logs_org_created", "audit_logs", ["organization_id", "created_at"]),
    ("ix_hr_employees_org_dept", "hr_employees", ["organization_id", "department_id"]),
    ("ix_fin_invoices_org_status", "fin_invoices", ["organization_id", "status"]),
    ("ix_fin_expenses_org_status_dept", "fin_expenses", ["organization_id", "status", "department_id"]),
    ("ix_crm_deals_org_stage", "crm_deals", ["organization_id", "stage"]),
    ("ix_ops_tasks_org_proj_status", "ops_tasks", ["organization_id", "project_id", "status"]),
    ("ix_sup_tickets_org_status_sla", "sup_tickets", ["organization_id", "status", "sla_due_at"]),
    ("ix_ai_executions_org_created", "ai_executions", ["organization_id", "created_at"]),
    ("ix_wf_exec_org_status_created", "workflow_executions", ["organization_id", "status", "created_at"]),
    ("ix_int_logs_org_created", "integration_logs", ["organization_id", "created_at"]),
)


def upgrade() -> None:
    for idx_name, table_name, cols in COMPOSITE_INDEXES:
        op.create_index(idx_name, table_name, cols)


def downgrade() -> None:
    for idx_name, table_name, _cols in reversed(COMPOSITE_INDEXES):
        op.drop_index(idx_name, table_name=table_name)
