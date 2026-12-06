from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class LeadCreate(BaseModel):
    company_name: str = Field(min_length=2, max_length=160)
    contact_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    source: str = Field(default="inbound", max_length=64)


class LeadOut(BaseModel):
    id: str
    organization_id: str
    company_name: str
    contact_name: str
    email: str
    source: str
    status: str


class ContactCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    account_name: str = Field(min_length=2, max_length=160)
    phone: str = Field(default="", max_length=48)
    title: str = Field(default="", max_length=120)


class ContactOut(BaseModel):
    id: str
    organization_id: str
    full_name: str
    email: str
    account_name: str
    phone: str
    title: str


class PipelineCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    stages: list[str] = Field(
        default_factory=lambda: ["Discovery", "Qualified", "Proposal", "Negotiation", "Closed Won"],
        min_length=2,
    )


class PipelineOut(BaseModel):
    id: str
    organization_id: str
    name: str
    stages: list[str]


class DealCreate(BaseModel):
    pipeline_id: str
    contact_id: str | None = None
    account_name: str = Field(min_length=2, max_length=160)
    title: str = Field(min_length=2, max_length=160)
    stage: str = Field(min_length=2, max_length=48)
    value: float = Field(gt=0)
    probability: int = Field(default=40, ge=0, le=100)


class DealStageUpdate(BaseModel):
    stage: str = Field(min_length=2, max_length=48)
    probability: int | None = Field(default=None, ge=0, le=100)


class DealOut(BaseModel):
    id: str
    organization_id: str
    pipeline_id: str
    contact_id: str | None
    account_name: str
    title: str
    stage: str
    value: float
    probability: int


class FollowUpCreate(BaseModel):
    deal_id: str
    due_date: date
    note: str = Field(min_length=3, max_length=1000)


class FollowUpOut(BaseModel):
    id: str
    organization_id: str
    deal_id: str
    due_date: date
    note: str
    status: str


class QuotationCreate(BaseModel):
    deal_id: str
    quote_number: str = Field(min_length=3, max_length=48)
    amount: float = Field(gt=0)
    valid_until: date


class QuotationOut(BaseModel):
    id: str
    organization_id: str
    deal_id: str
    quote_number: str
    amount: float
    valid_until: date
    status: str


class InteractionCreate(BaseModel):
    deal_id: str
    channel: Literal["email", "call", "meeting", "note"]
    summary: str = Field(min_length=3, max_length=2000)


class InteractionOut(BaseModel):
    id: str
    organization_id: str
    deal_id: str
    channel: str
    summary: str
    created_at: datetime
