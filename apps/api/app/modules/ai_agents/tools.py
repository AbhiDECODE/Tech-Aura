from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import OrganizationContext
from app.modules.ai_agents.rag import vector_search
from app.modules.analytics.service import (
    compute_department_analytics,
    compute_kpi_dashboard,
)
from app.modules.crm.service import list_deals, list_leads, list_quotations
from app.modules.finance.service import (
    approve_expense,
    compute_finance_summary,
    list_expenses,
    list_invoices,
)
from app.modules.hr.service import (
    list_employees,
    list_leave_requests,
    list_payroll_records,
)
from app.modules.marketing.service import list_campaigns, list_email_campaigns
from app.modules.operations.schemas import ApprovalCreate
from app.modules.operations.service import (
    compute_workload,
    create_approval,
    list_approvals,
    list_projects_with_progress,
)
from app.modules.support.schemas import TicketMessageCreate
from app.modules.support.service import (
    add_ticket_message,
    compute_sla_summary,
    list_kb_articles,
    list_tickets,
)


class _StrictToolInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EmptyInput(_StrictToolInput):
    pass


class SearchKnowledgeBaseInput(_StrictToolInput):
    query: str = Field(min_length=1, max_length=500)
    top_k: int = Field(default=3, ge=1, le=8)


class ProposeApprovalInput(_StrictToolInput):
    title: str = Field(min_length=3, max_length=180)
    module: str = Field(min_length=2, max_length=48)
    risk_level: str = Field(default="medium", pattern="^(low|medium|high)$")


class ProposeExpenseApprovalInput(_StrictToolInput):
    expense_id: str = Field(min_length=4, max_length=36)
    justification: str = Field(default="Reviewed by AI Finance Agent", max_length=300)


class DraftSupportReplyInput(_StrictToolInput):
    ticket_id: str = Field(min_length=4, max_length=36)
    reply_body: str = Field(min_length=5, max_length=2000)


ToolHandler = Callable[[AsyncSession, OrganizationContext, BaseModel], Awaitable[dict[str, Any]]]


@dataclass(frozen=True, slots=True)
class ToolDefinition:
    name: str
    description: str
    required_permission: str
    allowed_agents: frozenset[str]
    is_write_action: bool
    requires_approval: bool
    input_schema: type[BaseModel]
    handler: ToolHandler


async def _tool_get_executive_kpis(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    kpi = await compute_kpi_dashboard(session, context.organization_id)
    return kpi.model_dump()


async def _tool_get_department_analytics(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    rows = await compute_department_analytics(session, context.organization_id)
    return {"departments": [r.model_dump() for r in rows]}


async def _tool_get_finance_summary(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    summary = await compute_finance_summary(session, context.organization_id)
    return summary.model_dump()


async def _tool_read_finance_invoices(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    invoices = await list_invoices(session, context.organization_id)
    return {
        "count": len(invoices),
        "invoices": [
            {
                "id": inv.id,
                "invoice_number": inv.invoice_number,
                "amount": float(inv.amount),
                "paid_amount": float(inv.paid_amount),
                "status": inv.status,
            }
            for inv in invoices[:10]
        ],
    }


async def _tool_read_finance_expenses(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    expenses = await list_expenses(session, context.organization_id)
    return {
        "count": len(expenses),
        "expenses": [
            {
                "id": exp.id,
                "category": exp.category,
                "amount": float(exp.amount),
                "status": exp.status,
            }
            for exp in expenses[:10]
        ],
    }


async def _tool_read_hr_directory(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    employees = await list_employees(session, context.organization_id)
    return {
        "count": len(employees),
        "employees": [
            {
                "id": emp.id,
                "employee_code": emp.employee_code,
                "full_name": emp.full_name,
                "job_title": emp.job_title,
                "status": emp.status,
            }
            for emp in employees[:15]
        ],
    }


async def _tool_read_hr_leave_requests(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    leaves = await list_leave_requests(session, context.organization_id)
    return {
        "count": len(leaves),
        "leave_requests": [
            {
                "id": lv.id,
                "employee_id": lv.employee_id,
                "leave_type": lv.leave_type,
                "status": lv.status,
            }
            for lv in leaves[:10]
        ],
    }


async def _tool_read_hr_payroll_summary(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    records = await list_payroll_records(session, context.organization_id)
    return {
        "count": len(records),
        "total_net_amount": round(sum(float(r.net_amount) for r in records), 2),
        "records": [
            {
                "id": r.id,
                "employee_id": r.employee_id,
                "pay_period": r.pay_period,
                "net_amount": float(r.net_amount),
                "status": r.status,
            }
            for r in records[:10]
        ],
    }


async def _tool_read_crm_leads(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    leads = await list_leads(session, context.organization_id)
    return {
        "count": len(leads),
        "leads": [
            {"id": ld.id, "company_name": ld.company_name, "status": ld.status, "source": ld.source}
            for ld in leads[:10]
        ],
    }


async def _tool_read_crm_deals(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    deals = await list_deals(session, context.organization_id)
    return {
        "count": len(deals),
        "pipeline_total": round(sum(float(d.value) for d in deals), 2),
        "deals": [
            {"id": d.id, "title": d.title, "stage": d.stage, "value": float(d.value)}
            for d in deals[:10]
        ],
    }


async def _tool_read_crm_quotations(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    quotes = await list_quotations(session, context.organization_id)
    return {
        "count": len(quotes),
        "quotations": [
            {
                "id": q.id,
                "quote_number": q.quote_number,
                "total_amount": float(q.total_amount),
                "status": q.status,
            }
            for q in quotes[:10]
        ],
    }


async def _tool_read_marketing_campaigns(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    campaigns = await list_campaigns(session, context.organization_id)
    return {
        "count": len(campaigns),
        "campaigns": [
            {
                "id": c.id,
                "name": c.name,
                "channel": c.channel,
                "spend": float(c.spend),
                "leads_generated": c.leads_generated,
                "status": c.status,
            }
            for c in campaigns[:10]
        ],
    }


async def _tool_read_email_campaigns(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    emails = await list_email_campaigns(session, context.organization_id)
    return {
        "count": len(emails),
        "email_campaigns": [
            {
                "id": e.id,
                "subject": e.subject,
                "recipients_count": e.recipients_count,
                "open_rate": float(e.open_rate),
                "status": e.status,
            }
            for e in emails[:10]
        ],
    }


async def _tool_read_operations_projects(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    projects = await list_projects_with_progress(session, context.organization_id)
    return {"count": len(projects), "projects": [p.model_dump(mode="json") for p in projects[:10]]}


async def _tool_read_operations_approvals(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    approvals = await list_approvals(session, context.organization_id)
    return {
        "count": len(approvals),
        "approvals": [
            {
                "id": a.id,
                "title": a.title,
                "module": a.module,
                "status": a.status,
                "risk_level": a.risk_level,
            }
            for a in approvals[:10]
        ],
    }


async def _tool_read_operations_workload(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    workload = await compute_workload(session, context.organization_id)
    return {"entries": [w.model_dump() for w in workload[:10]]}


async def _tool_read_support_tickets(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    tickets = await list_tickets(session, context.organization_id)
    return {
        "count": len(tickets),
        "tickets": [
            {
                "id": t.id,
                "ticket_number": t.ticket_number,
                "subject": t.subject,
                "priority": t.priority,
                "status": t.status,
            }
            for t in tickets[:10]
        ],
    }


async def _tool_read_support_sla_summary(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    sla = await compute_sla_summary(session, context.organization_id)
    return sla.model_dump()


async def _tool_read_support_kb(
    session: AsyncSession,
    context: OrganizationContext,
    _args: BaseModel,
) -> dict[str, Any]:
    articles = await list_kb_articles(session, context.organization_id)
    return {
        "count": len(articles),
        "articles": [
            {"id": a.id, "slug": a.slug, "title": a.title, "category": a.category}
            for a in articles[:10]
        ],
    }


async def _tool_search_knowledge_base(
    session: AsyncSession,
    context: OrganizationContext,
    args: BaseModel,
) -> dict[str, Any]:
    parsed = SearchKnowledgeBaseInput.model_validate(args)
    hits = await vector_search(
        session,
        organization_id=context.organization_id,
        query=parsed.query,
        top_k=parsed.top_k,
    )
    return {
        "count": len(hits),
        "hits": [
            {
                "chunk_id": h.chunk_id,
                "source_title": h.source_title,
                "similarity": h.similarity,
                "injection_flagged": h.injection_flagged,
                "framed_context": h.framed_context,
            }
            for h in hits
        ],
    }


async def _tool_propose_approval_request(
    session: AsyncSession,
    context: OrganizationContext,
    args: BaseModel,
) -> dict[str, Any]:
    parsed = ProposeApprovalInput.model_validate(args)
    apr = await create_approval(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        payload=ApprovalCreate(
            title=parsed.title,
            module=parsed.module,
            risk_level=parsed.risk_level,  # type: ignore[arg-type]
        ),
    )
    return {"approval_id": apr.id, "title": apr.title, "status": apr.status}


async def _tool_propose_expense_approval(
    session: AsyncSession,
    context: OrganizationContext,
    args: BaseModel,
) -> dict[str, Any]:
    parsed = ProposeExpenseApprovalInput.model_validate(args)
    exp = await approve_expense(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        expense_id=parsed.expense_id,
    )
    return {"expense_id": exp.id, "status": exp.status, "amount": float(exp.amount)}


async def _tool_draft_support_ticket_reply(
    session: AsyncSession,
    context: OrganizationContext,
    args: BaseModel,
) -> dict[str, Any]:
    parsed = DraftSupportReplyInput.model_validate(args)
    msg = await add_ticket_message(
        session,
        organization_id=context.organization_id,
        actor_user_id=context.user_id,
        ticket_id=parsed.ticket_id,
        payload=TicketMessageCreate(sender_type="agent", body=parsed.reply_body),
    )
    return {"message_id": msg.id, "ticket_id": msg.ticket_id, "sender_type": msg.sender_type}


TOOL_REGISTRY: dict[str, ToolDefinition] = {
    "get_executive_kpis": ToolDefinition(
        name="get_executive_kpis",
        description="Read cross-module executive KPI totals for the active organization.",
        required_permission="analytics:read",
        allowed_agents=frozenset({"aura_orchestrator", "ceo_agent", "analytics_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_get_executive_kpis,
    ),
    "get_department_analytics": ToolDefinition(
        name="get_department_analytics",
        description="Read department headcount, projects, budgets, and expense breakdown.",
        required_permission="analytics:read",
        allowed_agents=frozenset({"ceo_agent", "analytics_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_get_department_analytics,
    ),
    "get_finance_summary": ToolDefinition(
        name="get_finance_summary",
        description="Read AR/AP, cash inflow/outflow, and budget utilization summary.",
        required_permission="finance:read",
        allowed_agents=frozenset({"ceo_agent", "finance_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_get_finance_summary,
    ),
    "read_finance_invoices": ToolDefinition(
        name="read_finance_invoices",
        description="Read recent organization customer invoices.",
        required_permission="finance:read",
        allowed_agents=frozenset({"finance_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_read_finance_invoices,
    ),
    "read_finance_expenses": ToolDefinition(
        name="read_finance_expenses",
        description="Read recent organization vendor expenses.",
        required_permission="finance:read",
        allowed_agents=frozenset({"finance_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_read_finance_expenses,
    ),
    "read_hr_directory": ToolDefinition(
        name="read_hr_directory",
        description="Read employee directory records for the active organization.",
        required_permission="hr:read",
        allowed_agents=frozenset({"hr_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_read_hr_directory,
    ),
    "read_hr_leave_requests": ToolDefinition(
        name="read_hr_leave_requests",
        description="Read employee leave requests and statuses.",
        required_permission="hr:read",
        allowed_agents=frozenset({"hr_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_read_hr_leave_requests,
    ),
    "read_hr_payroll_summary": ToolDefinition(
        name="read_hr_payroll_summary",
        description="Read sensitive payroll summary; requires elevated hr:write permission.",
        required_permission="hr:write",
        allowed_agents=frozenset({"hr_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_read_hr_payroll_summary,
    ),
    "read_crm_leads": ToolDefinition(
        name="read_crm_leads",
        description="Read CRM leads for the organization.",
        required_permission="crm:read",
        allowed_agents=frozenset({"sales_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_read_crm_leads,
    ),
    "read_crm_deals": ToolDefinition(
        name="read_crm_deals",
        description="Read CRM opportunity pipeline deals.",
        required_permission="crm:read",
        allowed_agents=frozenset({"sales_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_read_crm_deals,
    ),
    "read_crm_quotations": ToolDefinition(
        name="read_crm_quotations",
        description="Read CRM sales quotations.",
        required_permission="crm:read",
        allowed_agents=frozenset({"sales_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_read_crm_quotations,
    ),
    "read_marketing_campaigns": ToolDefinition(
        name="read_marketing_campaigns",
        description="Read active and planned marketing campaigns.",
        required_permission="marketing:read",
        allowed_agents=frozenset({"marketing_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_read_marketing_campaigns,
    ),
    "read_email_campaigns": ToolDefinition(
        name="read_email_campaigns",
        description="Read email campaign performance metrics.",
        required_permission="marketing:read",
        allowed_agents=frozenset({"marketing_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_read_email_campaigns,
    ),
    "read_operations_projects": ToolDefinition(
        name="read_operations_projects",
        description="Read operational projects and completion progress.",
        required_permission="operations:read",
        allowed_agents=frozenset({"operations_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_read_operations_projects,
    ),
    "read_operations_approvals": ToolDefinition(
        name="read_operations_approvals",
        description="Read pending and resolved operations approvals.",
        required_permission="operations:read",
        allowed_agents=frozenset({"operations_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_read_operations_approvals,
    ),
    "read_operations_workload": ToolDefinition(
        name="read_operations_workload",
        description="Read team workload distribution across tasks and projects.",
        required_permission="operations:read",
        allowed_agents=frozenset({"operations_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_read_operations_workload,
    ),
    "read_support_tickets": ToolDefinition(
        name="read_support_tickets",
        description="Read customer support ticket queue.",
        required_permission="support:read",
        allowed_agents=frozenset({"support_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_read_support_tickets,
    ),
    "read_support_sla_summary": ToolDefinition(
        name="read_support_sla_summary",
        description="Read SLA compliance and breach counts.",
        required_permission="support:read",
        allowed_agents=frozenset({"support_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_read_support_sla_summary,
    ),
    "read_support_kb": ToolDefinition(
        name="read_support_kb",
        description="Read customer support knowledge base articles.",
        required_permission="support:read",
        allowed_agents=frozenset({"support_agent"}),
        is_write_action=False,
        requires_approval=False,
        input_schema=EmptyInput,
        handler=_tool_read_support_kb,
    ),
    "search_knowledge_base": ToolDefinition(
        name="search_knowledge_base",
        description="Semantic vector search over tenant RAG knowledge base chunks.",
        required_permission="ai:invoke",
        allowed_agents=frozenset(
            {
                "aura_orchestrator",
                "ceo_agent",
                "hr_agent",
                "finance_agent",
                "sales_agent",
                "marketing_agent",
                "operations_agent",
                "support_agent",
                "analytics_agent",
            }
        ),
        is_write_action=False,
        requires_approval=False,
        input_schema=SearchKnowledgeBaseInput,
        handler=_tool_search_knowledge_base,
    ),
    "propose_approval_request": ToolDefinition(
        name="propose_approval_request",
        description="Create an operational approval item after human confirmation.",
        required_permission="operations:write",
        allowed_agents=frozenset({"aura_orchestrator", "ceo_agent", "operations_agent"}),
        is_write_action=True,
        requires_approval=True,
        input_schema=ProposeApprovalInput,
        handler=_tool_propose_approval_request,
    ),
    "propose_expense_approval": ToolDefinition(
        name="propose_expense_approval",
        description="Approve a pending vendor expense after human confirmation.",
        required_permission="finance:approve",
        allowed_agents=frozenset({"finance_agent"}),
        is_write_action=True,
        requires_approval=True,
        input_schema=ProposeExpenseApprovalInput,
        handler=_tool_propose_expense_approval,
    ),
    "draft_support_ticket_reply": ToolDefinition(
        name="draft_support_ticket_reply",
        description="Post an external customer reply on a support ticket after human confirmation.",
        required_permission="support:write",
        allowed_agents=frozenset({"support_agent"}),
        is_write_action=True,
        requires_approval=True,
        input_schema=DraftSupportReplyInput,
        handler=_tool_draft_support_ticket_reply,
    ),
}
