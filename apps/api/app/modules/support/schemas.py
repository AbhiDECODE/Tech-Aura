from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class TicketCreate(BaseModel):
    ticket_number: str = Field(min_length=3, max_length=32)
    customer_email: EmailStr
    subject: str = Field(min_length=3, max_length=200)
    priority: Literal["low", "normal", "high", "urgent"] = "normal"
    sla_hours: int = Field(default=24, ge=1, le=720)


class TicketOut(BaseModel):
    id: str
    organization_id: str
    ticket_number: str
    customer_email: str
    subject: str
    priority: str
    status: str
    sla_due_at: datetime
    sla_breached: bool


class TicketMessageCreate(BaseModel):
    sender_type: Literal["agent", "customer"] = "agent"
    body: str = Field(min_length=2, max_length=4000)


class TicketMessageOut(BaseModel):
    id: str
    organization_id: str
    ticket_id: str
    sender_type: str
    body: str
    created_at: datetime


class KbArticleCreate(BaseModel):
    slug: str = Field(min_length=2, max_length=120, pattern=r"^[a-z0-9-]+$")
    title: str = Field(min_length=3, max_length=180)
    category: str = Field(min_length=2, max_length=64)
    content: str = Field(min_length=10, max_length=20000)
    is_published: bool = True


class KbArticleOut(BaseModel):
    id: str
    organization_id: str
    slug: str
    title: str
    category: str
    content: str
    is_published: bool


class EscalationCreate(BaseModel):
    ticket_id: str
    severity: int = Field(default=2, ge=1, le=5)
    reason: str = Field(min_length=5, max_length=2000)


class EscalationOut(BaseModel):
    id: str
    organization_id: str
    ticket_id: str
    severity: int
    reason: str
    status: str


class SlaSummaryOut(BaseModel):
    total_tickets: int
    open_tickets: int
    escalated_tickets: int
    resolved_tickets: int
    sla_breached_count: int
