from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.security import OrganizationContext, require_permission
from app.modules.analytics import service
from app.modules.analytics.schemas import (
    AnalyticsReportCreate,
    AnalyticsReportOut,
    DepartmentAnalyticsOut,
    KpiDashboardOut,
)

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/kpis", response_model=KpiDashboardOut)
async def get_kpis(
    context: Annotated[OrganizationContext, Depends(require_permission("analytics:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    department_id: Annotated[str | None, Query()] = None,
) -> KpiDashboardOut:
    return await service.compute_kpi_dashboard(
        session,
        context.organization_id,
        department_id=department_id,
    )


@router.get("/departments", response_model=list[DepartmentAnalyticsOut])
async def get_department_analytics(
    context: Annotated[OrganizationContext, Depends(require_permission("analytics:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[DepartmentAnalyticsOut]:
    return await service.compute_department_analytics(session, context.organization_id)


@router.get("/reports", response_model=list[AnalyticsReportOut])
async def get_reports(
    context: Annotated[OrganizationContext, Depends(require_permission("analytics:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[AnalyticsReportOut]:
    rows = await service.list_reports(session, context.organization_id)
    return [
        AnalyticsReportOut(
            id=r.id,
            organization_id=r.organization_id,
            name=r.name,
            report_type=r.report_type,
            filters=r.filters_json,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post("/reports", response_model=AnalyticsReportOut, status_code=status.HTTP_201_CREATED)
async def post_report(
    payload: AnalyticsReportCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("analytics:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AnalyticsReportOut:
    r = await service.create_report(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return AnalyticsReportOut(
        id=r.id,
        organization_id=r.organization_id,
        name=r.name,
        report_type=r.report_type,
        filters=r.filters_json,
        created_at=r.created_at,
    )


@router.get("/export")
async def export_analytics_csv(
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("analytics:export"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> Response:
    csv_text = await service.export_department_csv(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="techaura-department-analytics.csv"'},
    )
