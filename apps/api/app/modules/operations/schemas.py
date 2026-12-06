from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str = Field(default="", max_length=1000)
    department_id: str | None = None
    due_date: date


class ProjectOut(BaseModel):
    id: str
    organization_id: str
    department_id: str | None
    name: str
    description: str
    due_date: date
    status: str
    progress_percent: int


class MilestoneCreate(BaseModel):
    project_id: str
    title: str = Field(min_length=2, max_length=160)
    due_date: date


class MilestoneOut(BaseModel):
    id: str
    organization_id: str
    project_id: str
    title: str
    due_date: date
    status: str


class TaskCreate(BaseModel):
    project_id: str
    milestone_id: str | None = None
    title: str = Field(min_length=2, max_length=180)
    assignee_user_id: str | None = None
    estimated_hours: float = Field(default=4.0, gt=0, le=500)
    priority: Literal["low", "medium", "high", "urgent"] = "medium"


class TaskStatusUpdate(BaseModel):
    status: Literal["todo", "in_progress", "done", "blocked"]


class TaskOut(BaseModel):
    id: str
    organization_id: str
    project_id: str
    milestone_id: str | None
    title: str
    assignee_user_id: str | None
    estimated_hours: float
    priority: str
    status: str


class TeamAssignmentCreate(BaseModel):
    project_id: str
    user_id: str
    allocation_percent: int = Field(ge=5, le=100)


class TeamAssignmentOut(BaseModel):
    id: str
    organization_id: str
    project_id: str
    user_id: str
    allocation_percent: int


class WorkloadEntryOut(BaseModel):
    user_id: str
    open_tasks: int
    total_estimated_hours: float
    total_allocation_percent: int


class ApprovalCreate(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    module: str = Field(min_length=2, max_length=48)
    risk_level: Literal["low", "medium", "high"] = "medium"


class ApprovalDecisionRequest(BaseModel):
    status: Literal["approved", "rejected"]
    decision_note: str = Field(default="", max_length=1000)


class ApprovalOut(BaseModel):
    id: str
    organization_id: str
    title: str
    module: str
    requested_by_user_id: str
    decided_by_user_id: str | None
    risk_level: str
    decision_note: str
    status: str
