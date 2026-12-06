from __future__ import annotations

from datetime import date

from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, DomainValidationError
from app.core.module_helpers import get_org_record_or_404
from app.modules.finance.models import (
    FinBudget,
    FinCustomer,
    FinExpense,
    FinInvoice,
    FinPayment,
    FinVendor,
)
from app.modules.finance.schemas import (
    BudgetCreate,
    CustomerCreate,
    ExpenseCreate,
    FinanceSummaryOut,
    InvoiceCreate,
    PaymentCreate,
    VendorCreate,
)
from app.services.audit_service import record_audit_event
from app.services.department_service import get_department_in_org


async def list_vendors(session: AsyncSession, organization_id: str) -> list[FinVendor]:
    stmt = (
        select(FinVendor)
        .where(FinVendor.organization_id == organization_id)
        .order_by(FinVendor.name.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_vendor(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: VendorCreate,
    ip_address: str | None = None,
) -> FinVendor:
    vendor = FinVendor(
        organization_id=organization_id,
        code=payload.code.strip().upper(),
        name=payload.name.strip(),
        email=payload.email.strip().lower(),
        payment_terms=payload.payment_terms.strip().upper(),
    )
    session.add(vendor)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise ConflictError("Vendor code already exists in organization.") from exc
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="finance.vendor.created",
        resource_type="fin_vendor",
        resource_id=vendor.id,
        ip_address=ip_address,
        metadata={"code": vendor.code},
    )
    return vendor


async def list_customers(session: AsyncSession, organization_id: str) -> list[FinCustomer]:
    stmt = (
        select(FinCustomer)
        .where(FinCustomer.organization_id == organization_id)
        .order_by(FinCustomer.name.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_customer(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: CustomerCreate,
    ip_address: str | None = None,
) -> FinCustomer:
    customer = FinCustomer(
        organization_id=organization_id,
        code=payload.code.strip().upper(),
        name=payload.name.strip(),
        billing_email=str(payload.billing_email).lower(),
    )
    session.add(customer)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise ConflictError("Customer code already exists in organization.") from exc
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="finance.customer.created",
        resource_type="fin_customer",
        resource_id=customer.id,
        ip_address=ip_address,
        metadata={"code": customer.code},
    )
    return customer


async def list_invoices(session: AsyncSession, organization_id: str) -> list[FinInvoice]:
    stmt = (
        select(FinInvoice)
        .where(FinInvoice.organization_id == organization_id)
        .order_by(desc(FinInvoice.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_invoice(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: InvoiceCreate,
    ip_address: str | None = None,
) -> FinInvoice:
    await get_org_record_or_404(
        session,
        FinCustomer,
        organization_id=organization_id,
        record_id=payload.customer_id,
        entity_name="Customer",
    )
    inv = FinInvoice(
        organization_id=organization_id,
        customer_id=payload.customer_id,
        invoice_number=payload.invoice_number.strip().upper(),
        amount=payload.amount,
        currency=payload.currency.upper(),
        due_date=payload.due_date,
        status="issued",
    )
    session.add(inv)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise ConflictError("Invoice number already exists in organization.") from exc
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="finance.invoice.created",
        resource_type="fin_invoice",
        resource_id=inv.id,
        ip_address=ip_address,
        metadata={"invoice_number": inv.invoice_number, "amount": payload.amount},
    )
    return inv


async def list_expenses(session: AsyncSession, organization_id: str) -> list[FinExpense]:
    stmt = (
        select(FinExpense)
        .where(FinExpense.organization_id == organization_id)
        .order_by(desc(FinExpense.created_at))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_expense(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: ExpenseCreate,
    ip_address: str | None = None,
) -> FinExpense:
    await get_org_record_or_404(
        session,
        FinVendor,
        organization_id=organization_id,
        record_id=payload.vendor_id,
        entity_name="Vendor",
    )
    if payload.department_id is not None:
        await get_department_in_org(
            session,
            organization_id=organization_id,
            department_id=payload.department_id,
        )
    exp = FinExpense(
        organization_id=organization_id,
        vendor_id=payload.vendor_id,
        department_id=payload.department_id,
        category=payload.category.strip(),
        description=payload.description.strip(),
        amount=payload.amount,
        due_date=payload.due_date,
        status="pending",
    )
    session.add(exp)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="finance.expense.created",
        resource_type="fin_expense",
        resource_id=exp.id,
        ip_address=ip_address,
        metadata={"category": exp.category, "amount": payload.amount},
    )
    return exp


async def approve_expense(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    expense_id: str,
    ip_address: str | None = None,
) -> FinExpense:
    exp = await get_org_record_or_404(
        session,
        FinExpense,
        organization_id=organization_id,
        record_id=expense_id,
        entity_name="Expense",
    )
    exp.status = "approved"
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="finance.expense.approved",
        resource_type="fin_expense",
        resource_id=exp.id,
        ip_address=ip_address,
        metadata={"amount": float(exp.amount)},
    )
    return exp


async def list_payments(session: AsyncSession, organization_id: str) -> list[FinPayment]:
    stmt = (
        select(FinPayment)
        .where(FinPayment.organization_id == organization_id)
        .order_by(desc(FinPayment.paid_date))
    )
    return list((await session.execute(stmt)).scalars().all())


async def record_payment(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: PaymentCreate,
    ip_address: str | None = None,
) -> FinPayment:
    if payload.direction == "inflow":
        if not payload.invoice_id or payload.expense_id:
            raise DomainValidationError("Inflow payment must reference invoice_id only.")
        inv = await get_org_record_or_404(
            session,
            FinInvoice,
            organization_id=organization_id,
            record_id=payload.invoice_id,
            entity_name="Invoice",
        )
        new_paid = float(inv.paid_amount) + payload.amount
        if new_paid > float(inv.amount):
            raise DomainValidationError("Payment exceeds invoice balance.")
        inv.paid_amount = new_paid
        inv.status = "paid" if new_paid >= float(inv.amount) else "partial"
    else:
        if not payload.expense_id or payload.invoice_id:
            raise DomainValidationError("Outflow payment must reference expense_id only.")
        exp = await get_org_record_or_404(
            session,
            FinExpense,
            organization_id=organization_id,
            record_id=payload.expense_id,
            entity_name="Expense",
        )
        exp.status = "paid"

    payment = FinPayment(
        organization_id=organization_id,
        direction=payload.direction,
        invoice_id=payload.invoice_id,
        expense_id=payload.expense_id,
        amount=payload.amount,
        method=payload.method,
        paid_date=payload.paid_date or date.today(),
    )
    session.add(payment)
    await session.flush()
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="finance.payment.recorded",
        resource_type="fin_payment",
        resource_id=payment.id,
        ip_address=ip_address,
        metadata={"direction": payment.direction, "amount": payload.amount},
    )
    return payment


async def list_budgets(session: AsyncSession, organization_id: str) -> list[FinBudget]:
    stmt = (
        select(FinBudget)
        .where(FinBudget.organization_id == organization_id)
        .order_by(desc(FinBudget.fiscal_period))
    )
    return list((await session.execute(stmt)).scalars().all())


async def create_budget(
    session: AsyncSession,
    *,
    organization_id: str,
    actor_user_id: str,
    payload: BudgetCreate,
    ip_address: str | None = None,
) -> FinBudget:
    await get_department_in_org(
        session,
        organization_id=organization_id,
        department_id=payload.department_id,
    )
    budget = FinBudget(
        organization_id=organization_id,
        department_id=payload.department_id,
        fiscal_period=payload.fiscal_period.strip(),
        allocated_amount=payload.allocated_amount,
    )
    session.add(budget)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise ConflictError("Budget already exists for department and fiscal period.") from exc
    await record_audit_event(
        session,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action="finance.budget.created",
        resource_type="fin_budget",
        resource_id=budget.id,
        ip_address=ip_address,
        metadata={"fiscal_period": budget.fiscal_period, "allocated": payload.allocated_amount},
    )
    return budget


async def compute_finance_summary(
    session: AsyncSession,
    organization_id: str,
) -> FinanceSummaryOut:
    invoices = await list_invoices(session, organization_id)
    expenses = await list_expenses(session, organization_id)
    payments = await list_payments(session, organization_id)
    budgets = await list_budgets(session, organization_id)

    ar = sum(max(0.0, float(i.amount) - float(i.paid_amount)) for i in invoices)
    ap = sum(float(e.amount) for e in expenses if e.status != "paid")
    inflow = sum(float(p.amount) for p in payments if p.direction == "inflow")
    outflow = sum(float(p.amount) for p in payments if p.direction == "outflow")
    return FinanceSummaryOut(
        accounts_receivable_total=round(ar, 2),
        accounts_payable_total=round(ap, 2),
        cash_inflow_total=round(inflow, 2),
        cash_outflow_total=round(outflow, 2),
        net_cash_flow=round(inflow - outflow, 2),
        total_budget_allocated=round(sum(float(b.allocated_amount) for b in budgets), 2),
        total_budget_spent=round(sum(float(b.spent_amount) for b in budgets), 2),
    )
