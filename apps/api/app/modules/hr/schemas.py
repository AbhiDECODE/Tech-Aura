from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class EmployeeCreate(BaseModel):
    employee_code: str = Field(min_length=2, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    job_title: str = Field(min_length=2, max_length=120)
    department_id: str | None = None
    employment_type: Literal["full_time", "part_time", "contractor"] = "full_time"
    status: Literal["active", "onboarding", "on_leave", "offboarded"] = "active"
    location: str = Field(default="Remote", min_length=2, max_length=120)
    hire_date: date | None = None


class EmployeeOut(BaseModel):
    id: str
    organization_id: str
    employee_code: str
    full_name: str
    email: str
    job_title: str
    department_id: str | None
    employment_type: str
    status: str
    location: str
    hire_date: date


class JobOpeningCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    department_id: str | None = None
    headcount_target: int = Field(default=1, ge=1, le=500)


class JobOpeningOut(BaseModel):
    id: str
    organization_id: str
    title: str
    department_id: str | None
    headcount_target: int
    status: str


class CandidateCreate(BaseModel):
    opening_id: str
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    stage: Literal["applied", "screening", "interview", "offer", "hired", "rejected"] = "applied"
    notes: str = Field(default="", max_length=2000)


class CandidateOut(BaseModel):
    id: str
    organization_id: str
    opening_id: str
    full_name: str
    email: str
    stage: str
    notes: str


class AttendanceCreate(BaseModel):
    employee_id: str
    work_date: date
    status: Literal["present", "remote", "absent", "half_day"] = "present"
    hours_worked: float = Field(default=8.0, ge=0.0, le=24.0)


class AttendanceOut(BaseModel):
    id: str
    organization_id: str
    employee_id: str
    work_date: date
    status: str
    hours_worked: float


class LeaveRequestCreate(BaseModel):
    employee_id: str
    leave_type: Literal["annual", "sick", "parental", "unpaid"]
    start_date: date
    end_date: date
    reason: str = Field(default="", max_length=1000)


class LeaveDecisionRequest(BaseModel):
    status: Literal["approved", "rejected"]


class LeaveRequestOut(BaseModel):
    id: str
    organization_id: str
    employee_id: str
    leave_type: str
    start_date: date
    end_date: date
    reason: str
    status: str
    reviewed_by_user_id: str | None


class PayrollCreate(BaseModel):
    employee_id: str
    pay_period: str = Field(min_length=4, max_length=32)
    gross_amount: float = Field(gt=0)
    deductions: float = Field(default=0.0, ge=0.0)
    currency: str = Field(default="USD", min_length=3, max_length=8)


class PayrollOut(BaseModel):
    id: str
    organization_id: str
    employee_id: str
    pay_period: str
    gross_amount: float
    deductions: float
    net_amount: float
    currency: str
    status: str


class EmployeeDocumentCreate(BaseModel):
    employee_id: str
    doc_type: Literal["contract", "id_verification", "tax_form", "review", "other"]
    file_name: str = Field(min_length=3, max_length=255)
    object_path: str = Field(min_length=3, max_length=300)


class EmployeeDocumentOut(BaseModel):
    id: str
    organization_id: str
    employee_id: str
    doc_type: str
    file_name: str
    storage_key: str
    created_at: datetime


class PerformanceReviewCreate(BaseModel):
    employee_id: str
    review_cycle: str = Field(min_length=2, max_length=48)
    rating: int = Field(ge=1, le=5)
    summary: str = Field(default="", max_length=2000)


class PerformanceReviewOut(BaseModel):
    id: str
    organization_id: str
    employee_id: str
    review_cycle: str
    rating: int
    summary: str
    reviewer_user_id: str
