from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.security import OrganizationContext, require_permission
from app.modules.hr import service
from app.modules.hr.schemas import (
    AttendanceCreate,
    AttendanceOut,
    CandidateCreate,
    CandidateOut,
    EmployeeCreate,
    EmployeeDocumentCreate,
    EmployeeDocumentOut,
    EmployeeOut,
    JobOpeningCreate,
    JobOpeningOut,
    LeaveDecisionRequest,
    LeaveRequestCreate,
    LeaveRequestOut,
    PayrollCreate,
    PayrollOut,
    PerformanceReviewCreate,
    PerformanceReviewOut,
)

router = APIRouter(prefix="/hr", tags=["hr"])


@router.get("/employees", response_model=list[EmployeeOut])
async def get_employees(
    context: Annotated[OrganizationContext, Depends(require_permission("hr:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[EmployeeOut]:
    rows = await service.list_employees(session, context.organization_id)
    return [
        EmployeeOut(
            id=r.id,
            organization_id=r.organization_id,
            employee_code=r.employee_code,
            full_name=r.full_name,
            email=r.email,
            job_title=r.job_title,
            department_id=r.department_id,
            employment_type=r.employment_type,
            status=r.status,
            location=r.location,
            hire_date=r.hire_date,
        )
        for r in rows
    ]


@router.post("/employees", response_model=EmployeeOut, status_code=status.HTTP_201_CREATED)
async def post_employee(
    payload: EmployeeCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("hr:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> EmployeeOut:
    r = await service.create_employee(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return EmployeeOut(
        id=r.id,
        organization_id=r.organization_id,
        employee_code=r.employee_code,
        full_name=r.full_name,
        email=r.email,
        job_title=r.job_title,
        department_id=r.department_id,
        employment_type=r.employment_type,
        status=r.status,
        location=r.location,
        hire_date=r.hire_date,
    )


@router.get("/openings", response_model=list[JobOpeningOut])
async def get_openings(
    context: Annotated[OrganizationContext, Depends(require_permission("hr:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[JobOpeningOut]:
    rows = await service.list_openings(session, context.organization_id)
    return [
        JobOpeningOut(
            id=r.id,
            organization_id=r.organization_id,
            title=r.title,
            department_id=r.department_id,
            headcount_target=r.headcount_target,
            status=r.status,
        )
        for r in rows
    ]


@router.post("/openings", response_model=JobOpeningOut, status_code=status.HTTP_201_CREATED)
async def post_opening(
    payload: JobOpeningCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("hr:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> JobOpeningOut:
    r = await service.create_opening(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return JobOpeningOut(
        id=r.id,
        organization_id=r.organization_id,
        title=r.title,
        department_id=r.department_id,
        headcount_target=r.headcount_target,
        status=r.status,
    )


@router.get("/candidates", response_model=list[CandidateOut])
async def get_candidates(
    context: Annotated[OrganizationContext, Depends(require_permission("hr:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[CandidateOut]:
    rows = await service.list_candidates(session, context.organization_id)
    return [
        CandidateOut(
            id=r.id,
            organization_id=r.organization_id,
            opening_id=r.opening_id,
            full_name=r.full_name,
            email=r.email,
            stage=r.stage,
            notes=r.notes,
        )
        for r in rows
    ]


@router.post("/candidates", response_model=CandidateOut, status_code=status.HTTP_201_CREATED)
async def post_candidate(
    payload: CandidateCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("hr:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> CandidateOut:
    r = await service.create_candidate(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return CandidateOut(
        id=r.id,
        organization_id=r.organization_id,
        opening_id=r.opening_id,
        full_name=r.full_name,
        email=r.email,
        stage=r.stage,
        notes=r.notes,
    )


@router.get("/attendance", response_model=list[AttendanceOut])
async def get_attendance(
    context: Annotated[OrganizationContext, Depends(require_permission("hr:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[AttendanceOut]:
    rows = await service.list_attendance(session, context.organization_id)
    return [
        AttendanceOut(
            id=r.id,
            organization_id=r.organization_id,
            employee_id=r.employee_id,
            work_date=r.work_date,
            status=r.status,
            hours_worked=float(r.hours_worked),
        )
        for r in rows
    ]


@router.post("/attendance", response_model=AttendanceOut, status_code=status.HTTP_201_CREATED)
async def post_attendance(
    payload: AttendanceCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("hr:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AttendanceOut:
    r = await service.record_attendance(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return AttendanceOut(
        id=r.id,
        organization_id=r.organization_id,
        employee_id=r.employee_id,
        work_date=r.work_date,
        status=r.status,
        hours_worked=float(r.hours_worked),
    )


@router.get("/leave-requests", response_model=list[LeaveRequestOut])
async def get_leave_requests(
    context: Annotated[OrganizationContext, Depends(require_permission("hr:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[LeaveRequestOut]:
    rows = await service.list_leave_requests(session, context.organization_id)
    return [
        LeaveRequestOut(
            id=r.id,
            organization_id=r.organization_id,
            employee_id=r.employee_id,
            leave_type=r.leave_type,
            start_date=r.start_date,
            end_date=r.end_date,
            reason=r.reason,
            status=r.status,
            reviewed_by_user_id=r.reviewed_by_user_id,
        )
        for r in rows
    ]


@router.post("/leave-requests", response_model=LeaveRequestOut, status_code=status.HTTP_201_CREATED)
async def post_leave_request(
    payload: LeaveRequestCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("hr:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> LeaveRequestOut:
    r = await service.create_leave_request(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return LeaveRequestOut(
        id=r.id,
        organization_id=r.organization_id,
        employee_id=r.employee_id,
        leave_type=r.leave_type,
        start_date=r.start_date,
        end_date=r.end_date,
        reason=r.reason,
        status=r.status,
        reviewed_by_user_id=r.reviewed_by_user_id,
    )


@router.patch("/leave-requests/{leave_id}/decision", response_model=LeaveRequestOut)
async def patch_leave_decision(
    leave_id: str,
    payload: LeaveDecisionRequest,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("hr:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> LeaveRequestOut:
    r = await service.decide_leave_request(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        leave_id=leave_id,
        decision=payload.status,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return LeaveRequestOut(
        id=r.id,
        organization_id=r.organization_id,
        employee_id=r.employee_id,
        leave_type=r.leave_type,
        start_date=r.start_date,
        end_date=r.end_date,
        reason=r.reason,
        status=r.status,
        reviewed_by_user_id=r.reviewed_by_user_id,
    )


@router.get("/payroll", response_model=list[PayrollOut])
async def get_payroll(
    context: Annotated[OrganizationContext, Depends(require_permission("hr:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[PayrollOut]:
    rows = await service.list_payroll_records(session, context.organization_id)
    return [
        PayrollOut(
            id=r.id,
            organization_id=r.organization_id,
            employee_id=r.employee_id,
            pay_period=r.pay_period,
            gross_amount=float(r.gross_amount),
            deductions=float(r.deductions),
            net_amount=float(r.net_amount),
            currency=r.currency,
            status=r.status,
        )
        for r in rows
    ]


@router.post("/payroll", response_model=PayrollOut, status_code=status.HTTP_201_CREATED)
async def post_payroll(
    payload: PayrollCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("hr:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> PayrollOut:
    r = await service.create_payroll_record(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return PayrollOut(
        id=r.id,
        organization_id=r.organization_id,
        employee_id=r.employee_id,
        pay_period=r.pay_period,
        gross_amount=float(r.gross_amount),
        deductions=float(r.deductions),
        net_amount=float(r.net_amount),
        currency=r.currency,
        status=r.status,
    )


@router.get("/documents", response_model=list[EmployeeDocumentOut])
async def get_employee_documents(
    context: Annotated[OrganizationContext, Depends(require_permission("hr:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[EmployeeDocumentOut]:
    rows = await service.list_employee_documents(session, context.organization_id)
    return [
        EmployeeDocumentOut(
            id=r.id,
            organization_id=r.organization_id,
            employee_id=r.employee_id,
            doc_type=r.doc_type,
            file_name=r.file_name,
            storage_key=r.storage_key,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post("/documents", response_model=EmployeeDocumentOut, status_code=status.HTTP_201_CREATED)
async def post_employee_document(
    payload: EmployeeDocumentCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("hr:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> EmployeeDocumentOut:
    r = await service.create_employee_document(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return EmployeeDocumentOut(
        id=r.id,
        organization_id=r.organization_id,
        employee_id=r.employee_id,
        doc_type=r.doc_type,
        file_name=r.file_name,
        storage_key=r.storage_key,
        created_at=r.created_at,
    )


@router.get("/performance", response_model=list[PerformanceReviewOut])
async def get_performance(
    context: Annotated[OrganizationContext, Depends(require_permission("hr:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[PerformanceReviewOut]:
    rows = await service.list_performance_reviews(session, context.organization_id)
    return [
        PerformanceReviewOut(
            id=r.id,
            organization_id=r.organization_id,
            employee_id=r.employee_id,
            review_cycle=r.review_cycle,
            rating=r.rating,
            summary=r.summary,
            reviewer_user_id=r.reviewer_user_id,
        )
        for r in rows
    ]


@router.post("/performance", response_model=PerformanceReviewOut, status_code=status.HTTP_201_CREATED)
async def post_performance(
    payload: PerformanceReviewCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("hr:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> PerformanceReviewOut:
    r = await service.create_performance_review(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return PerformanceReviewOut(
        id=r.id,
        organization_id=r.organization_id,
        employee_id=r.employee_id,
        review_cycle=r.review_cycle,
        rating=r.rating,
        summary=r.summary,
        reviewer_user_id=r.reviewer_user_id,
    )
