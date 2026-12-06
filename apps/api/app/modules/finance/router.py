from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.security import OrganizationContext, require_permission
from app.modules.finance import service
from app.modules.finance.schemas import (
    BudgetCreate,
    BudgetOut,
    CustomerCreate,
    CustomerOut,
    ExpenseCreate,
    ExpenseOut,
    FinanceSummaryOut,
    InvoiceCreate,
    InvoiceOut,
    PaymentCreate,
    PaymentOut,
    VendorCreate,
    VendorOut,
)

router = APIRouter(prefix="/finance", tags=["finance"])


@router.get("/summary", response_model=FinanceSummaryOut)
async def get_summary(
    context: Annotated[OrganizationContext, Depends(require_permission("finance:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> FinanceSummaryOut:
    return await service.compute_finance_summary(session, context.organization_id)


@router.get("/vendors", response_model=list[VendorOut])
async def get_vendors(
    context: Annotated[OrganizationContext, Depends(require_permission("finance:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[VendorOut]:
    rows = await service.list_vendors(session, context.organization_id)
    return [
        VendorOut(
            id=r.id,
            organization_id=r.organization_id,
            code=r.code,
            name=r.name,
            email=r.email,
            payment_terms=r.payment_terms,
            status=r.status,
        )
        for r in rows
    ]


@router.post("/vendors", response_model=VendorOut, status_code=status.HTTP_201_CREATED)
async def post_vendor(
    payload: VendorCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("finance:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> VendorOut:
    r = await service.create_vendor(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return VendorOut(
        id=r.id,
        organization_id=r.organization_id,
        code=r.code,
        name=r.name,
        email=r.email,
        payment_terms=r.payment_terms,
        status=r.status,
    )


@router.get("/customers", response_model=list[CustomerOut])
async def get_customers(
    context: Annotated[OrganizationContext, Depends(require_permission("finance:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[CustomerOut]:
    rows = await service.list_customers(session, context.organization_id)
    return [
        CustomerOut(
            id=r.id,
            organization_id=r.organization_id,
            code=r.code,
            name=r.name,
            billing_email=r.billing_email,
            status=r.status,
        )
        for r in rows
    ]


@router.post("/customers", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
async def post_customer(
    payload: CustomerCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("finance:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> CustomerOut:
    r = await service.create_customer(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return CustomerOut(
        id=r.id,
        organization_id=r.organization_id,
        code=r.code,
        name=r.name,
        billing_email=r.billing_email,
        status=r.status,
    )


@router.get("/invoices", response_model=list[InvoiceOut])
async def get_invoices(
    context: Annotated[OrganizationContext, Depends(require_permission("finance:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[InvoiceOut]:
    rows = await service.list_invoices(session, context.organization_id)
    return [
        InvoiceOut(
            id=r.id,
            organization_id=r.organization_id,
            customer_id=r.customer_id,
            invoice_number=r.invoice_number,
            amount=float(r.amount),
            paid_amount=float(r.paid_amount),
            currency=r.currency,
            due_date=r.due_date,
            status=r.status,
        )
        for r in rows
    ]


@router.post("/invoices", response_model=InvoiceOut, status_code=status.HTTP_201_CREATED)
async def post_invoice(
    payload: InvoiceCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("finance:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> InvoiceOut:
    r = await service.create_invoice(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return InvoiceOut(
        id=r.id,
        organization_id=r.organization_id,
        customer_id=r.customer_id,
        invoice_number=r.invoice_number,
        amount=float(r.amount),
        paid_amount=float(r.paid_amount),
        currency=r.currency,
        due_date=r.due_date,
        status=r.status,
    )


@router.get("/expenses", response_model=list[ExpenseOut])
async def get_expenses(
    context: Annotated[OrganizationContext, Depends(require_permission("finance:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[ExpenseOut]:
    rows = await service.list_expenses(session, context.organization_id)
    return [
        ExpenseOut(
            id=r.id,
            organization_id=r.organization_id,
            vendor_id=r.vendor_id,
            department_id=r.department_id,
            category=r.category,
            description=r.description,
            amount=float(r.amount),
            due_date=r.due_date,
            status=r.status,
        )
        for r in rows
    ]


@router.post("/expenses", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED)
async def post_expense(
    payload: ExpenseCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("finance:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ExpenseOut:
    r = await service.create_expense(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return ExpenseOut(
        id=r.id,
        organization_id=r.organization_id,
        vendor_id=r.vendor_id,
        department_id=r.department_id,
        category=r.category,
        description=r.description,
        amount=float(r.amount),
        due_date=r.due_date,
        status=r.status,
    )


@router.patch("/expenses/{expense_id}/approve", response_model=ExpenseOut)
async def patch_approve_expense(
    expense_id: str,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("finance:approve"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ExpenseOut:
    r = await service.approve_expense(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        expense_id=expense_id,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return ExpenseOut(
        id=r.id,
        organization_id=r.organization_id,
        vendor_id=r.vendor_id,
        department_id=r.department_id,
        category=r.category,
        description=r.description,
        amount=float(r.amount),
        due_date=r.due_date,
        status=r.status,
    )


@router.get("/payments", response_model=list[PaymentOut])
async def get_payments(
    context: Annotated[OrganizationContext, Depends(require_permission("finance:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[PaymentOut]:
    rows = await service.list_payments(session, context.organization_id)
    return [
        PaymentOut(
            id=r.id,
            organization_id=r.organization_id,
            direction=r.direction,
            invoice_id=r.invoice_id,
            expense_id=r.expense_id,
            amount=float(r.amount),
            method=r.method,
            paid_date=r.paid_date,
        )
        for r in rows
    ]


@router.post("/payments", response_model=PaymentOut, status_code=status.HTTP_201_CREATED)
async def post_payment(
    payload: PaymentCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("finance:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> PaymentOut:
    r = await service.record_payment(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return PaymentOut(
        id=r.id,
        organization_id=r.organization_id,
        direction=r.direction,
        invoice_id=r.invoice_id,
        expense_id=r.expense_id,
        amount=float(r.amount),
        method=r.method,
        paid_date=r.paid_date,
    )


@router.get("/budgets", response_model=list[BudgetOut])
async def get_budgets(
    context: Annotated[OrganizationContext, Depends(require_permission("finance:read"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[BudgetOut]:
    rows = await service.list_budgets(session, context.organization_id)
    return [
        BudgetOut(
            id=r.id,
            organization_id=r.organization_id,
            department_id=r.department_id,
            fiscal_period=r.fiscal_period,
            allocated_amount=float(r.allocated_amount),
            spent_amount=float(r.spent_amount),
        )
        for r in rows
    ]


@router.post("/budgets", response_model=BudgetOut, status_code=status.HTTP_201_CREATED)
async def post_budget(
    payload: BudgetCreate,
    request: Request,
    context: Annotated[OrganizationContext, Depends(require_permission("finance:write"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> BudgetOut:
    r = await service.create_budget(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return BudgetOut(
        id=r.id,
        organization_id=r.organization_id,
        department_id=r.department_id,
        fiscal_period=r.fiscal_period,
        allocated_amount=float(r.allocated_amount),
        spent_amount=float(r.spent_amount),
    )
