from __future__ import annotations

from datetime import date

from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import ConflictError, DomainValidationError
from app.core.module_helpers import get_org_record_or_404
from app.core.storage import SupabaseStorageClient
from app.modules.hr.models import (
    HrAttendanceRecord,
    HrCandidate,
    HrEmployee,
    HrEmployeeDocument,
    HrJobOpening,
    HrLeaveRequest,
    HrPayrollRecord,
    HrPerformanceReview,
)
from app.modules.hr.schemas import (
    AttendanceCreate,
    CandidateCreate,
    EmployeeCreate,
    EmployeeDocumentCreate,
    JobOpeningCreate,
    LeaveRequestCreate,
    PayrollCreate,
    PerformanceReviewCreate,
)
from app.services.audit_service import record_audit_event
from app.services.department_service import get_department_in_org


async def list_employees(session: AsyncSession, organization_id: str) -> list[HrEmployee]:
    stmt = (
        select(HrEmployee)
        .where(HrEmployee.organization_id == organization_id)
        .order_by(HrEmployee.full_name.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_employee(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: EmployeeCreate,
    ip_address: str | None = None,
) -> HrEmployee:
    if payload.department_id is not None:
        await get_department_in_org(
            session,
            organization_id=organization_id,
            department_id=payload.department_id,
        )
    emp = HrEmployee(
        organization_id=organization_id,
        employee_code=payload.employee_code.strip().upper(),
        full_name=payload.full_name.strip(),
        email=str(payload.email).lower(),
        job_title=payload.job_title.strip(),
        department_id=payload.department_id,
        employment_type=payload.employment_type,
        status=payload.status,
        location=payload.location.strip(),
        hire_date=payload.hire_date or date.today(),
    )
    session.add(emp)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise ConflictError("Employee code or email already exists in organization.") from exc

    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="hr.employee.created",
        resource_type="hr_employee",
        resource_id=emp.id,
        ip_address=ip_address,
        metadata={"employee_code": emp.employee_code},
    )
    return emp


async def list_openings(session: AsyncSession, organization_id: str) -> list[HrJobOpening]:
    stmt = (
        select(HrJobOpening)
        .where(HrJobOpening.organization_id == organization_id)
        .order_by(desc(HrJobOpening.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_opening(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: JobOpeningCreate,
    ip_address: str | None = None,
) -> HrJobOpening:
    if payload.department_id is not None:
        await get_department_in_org(
            session,
            organization_id=organization_id,
            department_id=payload.department_id,
        )
    opening = HrJobOpening(
        organization_id=organization_id,
        title=payload.title.strip(),
        department_id=payload.department_id,
        headcount_target=payload.headcount_target,
    )
    session.add(opening)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="hr.opening.created",
        resource_type="hr_job_opening",
        resource_id=opening.id,
        ip_address=ip_address,
        metadata={"title": opening.title},
    )
    return opening


async def list_candidates(session: AsyncSession, organization_id: str) -> list[HrCandidate]:
    stmt = (
        select(HrCandidate)
        .where(HrCandidate.organization_id == organization_id)
        .order_by(desc(HrCandidate.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_candidate(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: CandidateCreate,
    ip_address: str | None = None,
) -> HrCandidate:
    await get_org_record_or_404(
        session,
        HrJobOpening,
        organization_id=organization_id,
        record_id=payload.opening_id,
        entity_name="Job opening",
    )
    candidate = HrCandidate(
        organization_id=organization_id,
        opening_id=payload.opening_id,
        full_name=payload.full_name.strip(),
        email=str(payload.email).lower(),
        stage=payload.stage,
        notes=payload.notes.strip(),
    )
    session.add(candidate)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="hr.candidate.created",
        resource_type="hr_candidate",
        resource_id=candidate.id,
        ip_address=ip_address,
        metadata={"opening_id": payload.opening_id, "stage": candidate.stage},
    )
    return candidate


async def list_attendance(session: AsyncSession, organization_id: str) -> list[HrAttendanceRecord]:
    stmt = (
        select(HrAttendanceRecord)
        .where(HrAttendanceRecord.organization_id == organization_id)
        .order_by(desc(HrAttendanceRecord.work_date))
    )
    return list((await session.execute(stmt)).scalars().all())


async def record_attendance(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: AttendanceCreate,
    ip_address: str | None = None,
) -> HrAttendanceRecord:
    await get_org_record_or_404(
        session,
        HrEmployee,
        organization_id=organization_id,
        record_id=payload.employee_id,
        entity_name="Employee",
    )
    rec = HrAttendanceRecord(
        organization_id=organization_id,
        employee_id=payload.employee_id,
        work_date=payload.work_date,
        status=payload.status,
        hours_worked=payload.hours_worked,
    )
    session.add(rec)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise ConflictError("Attendance already recorded for employee on this date.") from exc
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="hr.attendance.recorded",
        resource_type="hr_attendance",
        resource_id=rec.id,
        ip_address=ip_address,
        metadata={"employee_id": payload.employee_id, "work_date": str(payload.work_date)},
    )
    return rec


async def list_leave_requests(session: AsyncSession, organization_id: str) -> list[HrLeaveRequest]:
    stmt = (
        select(HrLeaveRequest)
        .where(HrLeaveRequest.organization_id == organization_id)
        .order_by(desc(HrLeaveRequest.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_leave_request(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: LeaveRequestCreate,
    ip_address: str | None = None,
) -> HrLeaveRequest:
    if payload.end_date < payload.start_date:
        raise DomainValidationError("Leave end_date cannot be earlier than start_date.")
    await get_org_record_or_404(
        session,
        HrEmployee,
        organization_id=organization_id,
        record_id=payload.employee_id,
        entity_name="Employee",
    )
    leave = HrLeaveRequest(
        organization_id=organization_id,
        employee_id=payload.employee_id,
        leave_type=payload.leave_type,
        start_date=payload.start_date,
        end_date=payload.end_date,
        reason=payload.reason.strip(),
        status="pending",
    )
    session.add(leave)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="hr.leave.requested",
        resource_type="hr_leave_request",
        resource_id=leave.id,
        ip_address=ip_address,
        metadata={"leave_type": leave.leave_type},
    )
    return leave


async def decide_leave_request(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    leave_id: str,
    decision: str,
    ip_address: str | None = None,
) -> HrLeaveRequest:
    leave = await get_org_record_or_404(
        session,
        HrLeaveRequest,
        organization_id=organization_id,
        record_id=leave_id,
        entity_name="Leave request",
    )
    leave.status = decision
    leave.reviewed_by_user_id = actor_user_id
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=f"hr.leave.{decision}",
        resource_type="hr_leave_request",
        resource_id=leave.id,
        ip_address=ip_address,
        metadata={"employee_id": leave.employee_id},
    )
    return leave


async def list_payroll_records(session: AsyncSession, organization_id: str) -> list[HrPayrollRecord]:
    stmt = (
        select(HrPayrollRecord)
        .where(HrPayrollRecord.organization_id == organization_id)
        .order_by(desc(HrPayrollRecord.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_payroll_record(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: PayrollCreate,
    ip_address: str | None = None,
) -> HrPayrollRecord:
    if payload.deductions > payload.gross_amount:
        raise DomainValidationError("Deductions cannot exceed gross_amount.")
    await get_org_record_or_404(
        session,
        HrEmployee,
        organization_id=organization_id,
        record_id=payload.employee_id,
        entity_name="Employee",
    )
    net = round(payload.gross_amount - payload.deductions, 2)
    rec = HrPayrollRecord(
        organization_id=organization_id,
        employee_id=payload.employee_id,
        pay_period=payload.pay_period.strip(),
        gross_amount=payload.gross_amount,
        deductions=payload.deductions,
        net_amount=net,
        currency=payload.currency.upper(),
        status="draft",
    )
    session.add(rec)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="hr.payroll.created",
        resource_type="hr_payroll",
        resource_id=rec.id,
        ip_address=ip_address,
        metadata={"pay_period": rec.pay_period, "net_amount": net},
    )
    return rec


async def list_employee_documents(
    session: AsyncSession,
    organization_id: str,
) -> list[HrEmployeeDocument]:
    stmt = (
        select(HrEmployeeDocument)
        .where(HrEmployeeDocument.organization_id == organization_id)
        .order_by(desc(HrEmployeeDocument.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_employee_document(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: EmployeeDocumentCreate,
    ip_address: str | None = None,
) -> HrEmployeeDocument:
    await get_org_record_or_404(
        session,
        HrEmployee,
        organization_id=organization_id,
        record_id=payload.employee_id,
        entity_name="Employee",
    )
    storage = SupabaseStorageClient(get_settings())
    key = storage.organization_object_key(
        organization_id,
        f"hr/{payload.employee_id}/{payload.object_path}",
    )
    doc = HrEmployeeDocument(
        organization_id=organization_id,
        employee_id=payload.employee_id,
        doc_type=payload.doc_type,
        file_name=payload.file_name.strip(),
        storage_key=key,
    )
    session.add(doc)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="hr.document.registered",
        resource_type="hr_employee_document",
        resource_id=doc.id,
        ip_address=ip_address,
        metadata={"storage_key": key},
    )
    return doc


async def list_performance_reviews(
    session: AsyncSession,
    organization_id: str,
) -> list[HrPerformanceReview]:
    stmt = (
        select(HrPerformanceReview)
        .where(HrPerformanceReview.organization_id == organization_id)
        .order_by(desc(HrPerformanceReview.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_performance_review(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: PerformanceReviewCreate,
    ip_address: str | None = None,
) -> HrPerformanceReview:
    await get_org_record_or_404(
        session,
        HrEmployee,
        organization_id=organization_id,
        record_id=payload.employee_id,
        entity_name="Employee",
    )
    review = HrPerformanceReview(
        organization_id=organization_id,
        employee_id=payload.employee_id,
        review_cycle=payload.review_cycle.strip(),
        rating=payload.rating,
        summary=payload.summary.strip(),
        reviewer_user_id=actor_user_id,
    )
    session.add(review)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="hr.performance.reviewed",
        resource_type="hr_performance_review",
        resource_id=review.id,
        ip_address=ip_address,
        metadata={"rating": review.rating, "cycle": review.review_cycle},
    )
    return review
