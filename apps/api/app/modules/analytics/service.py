from __future__ import annotations

import csv
import io

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import Department
from app.modules.analytics.models import AnalyticsReport
from app.modules.analytics.schemas import (
    AnalyticsReportCreate,
    DepartmentAnalyticsOut,
    KpiDashboardOut,
)
from app.modules.crm.models import CrmDeal
from app.modules.finance.models import FinBudget, FinExpense, FinInvoice
from app.modules.hr.models import HrEmployee
from app.modules.marketing.models import MktCampaign
from app.modules.operations.models import OpsProject
from app.modules.support.models import SupTicket
from app.services.audit_service import record_audit_event
from app.services.department_service import get_department_in_org

_CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _sanitize_csv_cell(value: object) -> object:
    if isinstance(value, str) and value.startswith(_CSV_FORMULA_PREFIXES):
        return f"'{value}"
    return value


async def compute_kpi_dashboard(
    session: AsyncSession,
    organization_id: str,
    *,
    department_id: str | None = None,
) -> KpiDashboardOut:
    """Compute executive KPIs via SQL aggregate queries (O(1) Python memory)."""
    if department_id is not None:
        await get_department_in_org(
            session,
            organization_id=organization_id,
            department_id=department_id,
        )

    emp_stmt = select(func.count(HrEmployee.id)).where(HrEmployee.organization_id == organization_id)
    if department_id is not None:
        emp_stmt = emp_stmt.where(HrEmployee.department_id == department_id)
    employees_count = int((await session.execute(emp_stmt)).scalar_one())

    dept_stmt = select(func.count(Department.id)).where(Department.organization_id == organization_id)
    if department_id is not None:
        dept_stmt = dept_stmt.where(Department.id == department_id)
    departments_count = int((await session.execute(dept_stmt)).scalar_one())

    invoices_total = float(
        (
            await session.execute(
                select(func.coalesce(func.sum(FinInvoice.amount), 0.0)).where(
                    FinInvoice.organization_id == organization_id
                )
            )
        ).scalar_one()
    )

    exp_stmt = select(func.coalesce(func.sum(FinExpense.amount), 0.0)).where(
        FinExpense.organization_id == organization_id
    )
    if department_id is not None:
        exp_stmt = exp_stmt.where(FinExpense.department_id == department_id)
    expenses_total = float((await session.execute(exp_stmt)).scalar_one())

    pipeline_value = float(
        (
            await session.execute(
                select(func.coalesce(func.sum(CrmDeal.value), 0.0)).where(
                    CrmDeal.organization_id == organization_id
                )
            )
        ).scalar_one()
    )

    active_campaigns = int(
        (
            await session.execute(
                select(func.count(MktCampaign.id)).where(
                    MktCampaign.organization_id == organization_id,
                    MktCampaign.status == "active",
                )
            )
        ).scalar_one()
    )

    proj_stmt = select(func.count(OpsProject.id)).where(OpsProject.organization_id == organization_id)
    if department_id is not None:
        proj_stmt = proj_stmt.where(OpsProject.department_id == department_id)
    active_projects = int((await session.execute(proj_stmt)).scalar_one())

    open_tickets = int(
        (
            await session.execute(
                select(func.count(SupTicket.id)).where(
                    SupTicket.organization_id == organization_id,
                    SupTicket.status != "resolved",
                )
            )
        ).scalar_one()
    )

    return KpiDashboardOut(
        organization_id=organization_id,
        employees_count=employees_count,
        departments_count=departments_count,
        invoices_total=round(invoices_total, 2),
        expenses_total=round(expenses_total, 2),
        pipeline_value=round(pipeline_value, 2),
        active_campaigns=active_campaigns,
        active_projects=active_projects,
        open_tickets=open_tickets,
    )


async def compute_department_analytics(
    session: AsyncSession,
    organization_id: str,
) -> list[DepartmentAnalyticsOut]:
    """Compute per-department rollups using SQL GROUP BY aggregates."""
    depts = list(
        (
            await session.execute(
                select(Department)
                .where(Department.organization_id == organization_id)
                .order_by(Department.name.asc())
            )
        )
        .scalars()
        .all()
    )

    emp_counts = {
        dept_id: int(cnt)
        for dept_id, cnt in (
            await session.execute(
                select(HrEmployee.department_id, func.count(HrEmployee.id))
                .where(
                    HrEmployee.organization_id == organization_id,
                    HrEmployee.department_id.is_not(None),
                )
                .group_by(HrEmployee.department_id)
            )
        ).all()
    }
    proj_counts = {
        dept_id: int(cnt)
        for dept_id, cnt in (
            await session.execute(
                select(OpsProject.department_id, func.count(OpsProject.id))
                .where(
                    OpsProject.organization_id == organization_id,
                    OpsProject.department_id.is_not(None),
                )
                .group_by(OpsProject.department_id)
            )
        ).all()
    }
    budget_sums = {
        dept_id: float(total)
        for dept_id, total in (
            await session.execute(
                select(FinBudget.department_id, func.coalesce(func.sum(FinBudget.allocated_amount), 0.0))
                .where(FinBudget.organization_id == organization_id)
                .group_by(FinBudget.department_id)
            )
        ).all()
    }
    expense_sums = {
        dept_id: float(total)
        for dept_id, total in (
            await session.execute(
                select(FinExpense.department_id, func.coalesce(func.sum(FinExpense.amount), 0.0))
                .where(
                    FinExpense.organization_id == organization_id,
                    FinExpense.department_id.is_not(None),
                )
                .group_by(FinExpense.department_id)
            )
        ).all()
    }

    return [
        DepartmentAnalyticsOut(
            department_id=d.id,
            department_code=d.code,
            department_name=d.name,
            employee_count=emp_counts.get(d.id, 0),
            project_count=proj_counts.get(d.id, 0),
            budget_allocated=round(budget_sums.get(d.id, 0.0), 2),
            expenses_logged=round(expense_sums.get(d.id, 0.0), 2),
        )
        for d in depts
    ]


async def list_reports(session: AsyncSession, organization_id: str) -> list[AnalyticsReport]:
    stmt = (
        select(AnalyticsReport)
        .where(AnalyticsReport.organization_id == organization_id)
        .order_by(desc(AnalyticsReport.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_report(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: AnalyticsReportCreate,
    ip_address: str | None = None,
) -> AnalyticsReport:
    report = AnalyticsReport(
        organization_id=organization_id,
        name=payload.name.strip(),
        report_type=payload.report_type,
        filters_json=payload.filters,
        created_by_user_id=actor_user_id,
    )
    session.add(report)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="analytics.report.created",
        resource_type="analytics_report",
        resource_id=report.id,
        ip_address=ip_address,
        metadata={"report_type": report.report_type},
    )
    return report


async def export_department_csv(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    ip_address: str | None = None,
) -> str:
    rows = await compute_department_analytics(session, organization_id)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "department_id",
            "department_code",
            "department_name",
            "employee_count",
            "project_count",
            "budget_allocated",
            "expenses_logged",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                _sanitize_csv_cell(r.department_id),
                _sanitize_csv_cell(r.department_code),
                _sanitize_csv_cell(r.department_name),
                r.employee_count,
                r.project_count,
                r.budget_allocated,
                r.expenses_logged,
            ]
        )

    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="analytics.export.csv",
        resource_type="analytics_export",
        ip_address=ip_address,
        metadata={"row_count": len(rows)},
    )
    return buf.getvalue()
