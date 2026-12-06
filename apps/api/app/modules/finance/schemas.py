from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class VendorCreate(BaseModel):
    code: str = Field(min_length=2, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=2, max_length=160)
    email: str = Field(default="", max_length=320)
    payment_terms: str = Field(default="NET30", max_length=32)


class VendorOut(BaseModel):
    id: str
    organization_id: str
    code: str
    name: str
    email: str
    payment_terms: str
    status: str


class CustomerCreate(BaseModel):
    code: str = Field(min_length=2, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=2, max_length=160)
    billing_email: EmailStr


class CustomerOut(BaseModel):
    id: str
    organization_id: str
    code: str
    name: str
    billing_email: str
    status: str


class InvoiceCreate(BaseModel):
    customer_id: str
    invoice_number: str = Field(min_length=3, max_length=48)
    amount: float = Field(gt=0)
    currency: str = Field(default="USD", min_length=3, max_length=8)
    due_date: date


class InvoiceOut(BaseModel):
    id: str
    organization_id: str
    customer_id: str
    invoice_number: str
    amount: float
    paid_amount: float
    currency: str
    due_date: date
    status: str


class ExpenseCreate(BaseModel):
    vendor_id: str
    department_id: str | None = None
    category: str = Field(min_length=2, max_length=64)
    description: str = Field(default="", max_length=1000)
    amount: float = Field(gt=0)
    due_date: date


class ExpenseOut(BaseModel):
    id: str
    organization_id: str
    vendor_id: str
    department_id: str | None
    category: str
    description: str
    amount: float
    due_date: date
    status: str


class PaymentCreate(BaseModel):
    direction: Literal["inflow", "outflow"]
    invoice_id: str | None = None
    expense_id: str | None = None
    amount: float = Field(gt=0)
    method: Literal["ach", "wire", "card", "stripe"] = "ach"
    paid_date: date | None = None


class PaymentOut(BaseModel):
    id: str
    organization_id: str
    direction: str
    invoice_id: str | None
    expense_id: str | None
    amount: float
    method: str
    paid_date: date


class BudgetCreate(BaseModel):
    department_id: str
    fiscal_period: str = Field(min_length=4, max_length=32)
    allocated_amount: float = Field(gt=0)


class BudgetOut(BaseModel):
    id: str
    organization_id: str
    department_id: str
    fiscal_period: str
    allocated_amount: float
    spent_amount: float


class FinanceSummaryOut(BaseModel):
    accounts_receivable_total: float
    accounts_payable_total: float
    cash_inflow_total: float
    cash_outflow_total: float
    net_cash_flow: float
    total_budget_allocated: float
    total_budget_spent: float
