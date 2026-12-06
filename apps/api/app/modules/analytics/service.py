from __future__ import annotations

import csv
import io

from sqlalchemy import desc, select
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


async def compute_kpi_dashboard(
    session: AsyncSession,
    organization_id: str,
    *,
    department_id: str | None = None,
) -> KpiDashboardOut:
    if department_id is not None:
        await get_department_in_org(
            session,
            organization_id=organization_id,
            department_id=department_id,
        )

    emp_stmt = select(HrEmployee).where(HrEmployee.organization_id == organization_id)
    if department_id is not None:
        emp_stmt = emp_stmt.where(HrEmployee.department_id == department_id)
    employees = list((await session.execute(emp_stmt)).scalars().all())

    dept_stmt = select(Department).where(Department.organization_id == organization_id)
    if department_id is not None:
        dept_stmt = dept_stmt.where(Department.id == department_id)
    departments = list((await session.execute(dept_stmt)).scalars().all())

    invoices = list(
        (
            await session.execute(
                select(FinInvoice).where(FinInvoice.organization_id == organization_id)
            )
        )
        .scalars()
        .all()
    )

    exp_stmt = select(FinExpense).where(FinExpense.organization_id == organization_id)
    if department_id is not None:
        exp_stmt = exp_stmt.where(FinExpense.department_id == department_id)
    expenses = list((await session.execute(exp_stmt)).scalars().all())

    deals = list(
        (
            await session.execute(
                select(CrmDeal).where(CrmDeal.organization_id == organization_id)
            )
        )
        .scalars()
        .all()
    )
    campaigns = list(
        (
            await session.execute(
                select(MktCampaign).where(
                    MktCampaign.organization_id == organization_id,
                    MktCampaign.status == "active",
                )
            )
        )
        .scalars()
        .all()
    )

    proj_stmt = select(OpsProject).where(OpsProject.organization_id == organization_id)
    if department_id is not None:
        proj_stmt = proj_stmt.where(OpsProject.department_id == department_id)
    projects = list((await session.execute(proj_stmt)).scalars().all())

    tickets = list(
        (
            await session.execute(
                select(SupTicket).where(
                    SupTicket.organization_id == organization_id,
                    SupTicket.status != "resolved",
                )
            )
        )
        .scalars()
        .all()
    )

    return KpiDashboardOut(
        organization_id=organization_id,
        employees_count=len(employees),
        departments_count=len(departments),
        invoices_total=round(sum(float(i.amount) for i in invoices), 2),
        expenses_total=round(sum(float(e.amount) for e in expenses), 2),
        pipeline_value=round(sum(float(d.value) for d in deals), 2),
        active_campaigns=len(campaigns),
        active_projects=len(projects),
        open_tickets=len(tickets),
    )


async def compute_department_analytics(
    session: AsyncSession,
    organization_id: str,
) -> list[DepartmentAnalyticsOut]:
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
    employees = list(
        (
            await session.execute(
                select(HrEmployee).where(HrEmployee.organization_id == organization_id)
            )
        )
        .scalars()
        .all()
    )
    projects = list(
        (
            await session.execute(
                select(OpsProject).where(OpsProject.organization_id == organization_id)
            )
        )
        .scalars()
        .all()
    )
    budgets = list(
        (
            await session.execute(
                select(FinBudget).where(FinBudget.organization_id == organization_id)
            )
        )
        .scalars()
        .all()
    )
    expenses = list(
        (
            await session.execute(
                select(FinExpense).where(FinExpense.organization_id == organization_id)
            )
        )
        .scalars()
        .all()
    )

    return [
        DepartmentAnalyticsOut(
            department_id=d.id,
            department_code=d.code,
            department_name=d.name,
            employee_count=sum(1 for e in employees if e.department_id == d.id),
            project_count=sum(1 for p in projects if p.department_id == d.id),
            budget_allocated=round(
                sum(float(b.allocated_amount) for b in budgets if b.department_id == d.id),
                2,
            ),
            expenses_logged=round(
                sum(float(ex.amount) for ex in expenses if ex.department_id == d.id),
                2,
            ),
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
                r.department_id,
                r.department_code,
                r.department_name,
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
