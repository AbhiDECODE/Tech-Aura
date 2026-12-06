from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class KpiDashboardOut(BaseModel):
    organization_id: str
    employees_count: int
    departments_count: int
    invoices_total: float
    expenses_total: float
    pipeline_value: float
    active_campaigns: int
    active_projects: int
    open_tickets: int


class DepartmentAnalyticsOut(BaseModel):
    department_id: str
    department_code: str
    department_name: str
    employee_count: int
    project_count: int
    budget_allocated: float
    expenses_logged: float


class AnalyticsReportCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    report_type: Literal["executive_kpi", "department_breakdown", "finance_cashflow", "crm_pipeline"]
    filters: dict[str, object] = Field(default_factory=dict)


class AnalyticsReportOut(BaseModel):
    id: str
    organization_id: str
    name: str
    report_type: str
    filters: dict[str, object]
    created_at: datetime
