from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import Permission, Role, RolePermission


@dataclass(frozen=True, slots=True)
class PermissionSpec:
    code: str
    module: str
    description: str


PERMISSION_CATALOG: tuple[PermissionSpec, ...] = (
    PermissionSpec("organization:read", "organization", "Read active organization profile"),
        PermissionSpec("organization:manage", "organization", "Update organization settings"),
        PermissionSpec("users:read", "users", "List organization user profiles"),
        PermissionSpec("users:manage", "users", "Manage user status within organization"),
        PermissionSpec("memberships:read", "memberships", "View organization members"),
        PermissionSpec(
            "memberships:manage",
            "memberships",
            "Invite, update, or remove organization members",
        ),
        PermissionSpec("roles:read", "roles", "View roles and permission assignments"),
        PermissionSpec("roles:manage", "roles", "Create roles and modify role permissions"),
        PermissionSpec("departments:read", "departments", "List and inspect departments"),
        PermissionSpec("departments:manage", "departments", "Create, edit, or delete departments"),
        PermissionSpec("finance:read", "finance", "View financial ledgers and budgets"),
        PermissionSpec("finance:write", "finance", "Create invoices and ledger entries"),
        PermissionSpec("finance:approve", "finance", "Approve financial disbursements"),
        PermissionSpec("hr:read", "hr", "View employee records and org charts"),
        PermissionSpec("hr:write", "hr", "Manage employee lifecycle and onboarding"),
        PermissionSpec("crm:read", "crm", "View CRM accounts and deal pipelines"),
        PermissionSpec("crm:write", "crm", "Create and update CRM opportunities"),
        PermissionSpec("marketing:read", "marketing", "View marketing campaigns and attribution"),
        PermissionSpec("marketing:write", "marketing", "Create and launch marketing campaigns"),
        PermissionSpec("operations:read", "operations", "View operational SOPs and SLAs"),
        PermissionSpec("operations:write", "operations", "Manage operational SOPs and workflows"),
        PermissionSpec("support:read", "support", "View customer support tickets"),
        PermissionSpec("support:write", "support", "Respond to and resolve support tickets"),
        PermissionSpec("documents:read", "documents", "Read tenant documents and signed URLs"),
        PermissionSpec("documents:write", "documents", "Upload and register tenant documents"),
        PermissionSpec("audit:read", "audit", "Read immutable organization audit logs"),
        PermissionSpec("ai:invoke", "ai", "Execute AI completions and read provider list"),
        PermissionSpec("ai:manage", "ai", "Configure AI providers and agent policies"),
        PermissionSpec("jobs:read", "jobs", "Inspect background job statuses"),
        PermissionSpec("jobs:enqueue", "jobs", "Enqueue asynchronous background worker jobs"),
        PermissionSpec("analytics:read", "analytics", "View executive and department KPI analytics"),
        PermissionSpec("analytics:export", "analytics", "Export analytics reports and CSV datasets"),
        PermissionSpec("workflows:read", "workflows", "View AURAFLOW workflows, versions, and logs"),
        PermissionSpec("workflows:write", "workflows", "Design, edit, activate, and version workflows"),
        PermissionSpec("workflows:execute", "workflows", "Trigger, cancel, and replay workflow runs"),
        PermissionSpec("workflows:approve", "workflows", "Approve human approval workflow gates"),
        PermissionSpec("integrations:read", "integrations", "View Integration Hub status and logs"),
        PermissionSpec("integrations:manage", "integrations", "Configure, authorize, and revoke integrations"),
        PermissionSpec("integrations:execute", "integrations", "Invoke actions on connected integrations"),
)

ALL_PERMISSION_CODES: frozenset[str] = frozenset(p.code for p in PERMISSION_CATALOG)


@dataclass(frozen=True, slots=True)
class DefaultRoleSpec:
    slug: str
    name: str
    description: str
    permissions: frozenset[str]


DEFAULT_ROLE_SPECS: tuple[DefaultRoleSpec, ...] = (
    DefaultRoleSpec(
        slug="owner",
        name="Owner",
        description="Unrestricted workspace owner with full governance control.",
        permissions=ALL_PERMISSION_CODES,
    ),
    DefaultRoleSpec(
        slug="admin",
        name="Admin",
        description="System administrator managing members, departments, roles, and security.",
        permissions=ALL_PERMISSION_CODES - frozenset({"organization:manage"}),
    ),
    DefaultRoleSpec(
        slug="ceo",
        name="CEO",
        description="Executive leadership with cross-module visibility and approval authority.",
        permissions=frozenset(
            {
                "organization:read",
                "users:read",
                "memberships:read",
                "roles:read",
                "departments:read",
                "departments:manage",
                "finance:read",
                "finance:approve",
                "hr:read",
                "crm:read",
                "marketing:read",
                "operations:read",
                "support:read",
                "documents:read",
                "audit:read",
                "ai:invoke",
                "ai:manage",
                "jobs:read",
                "jobs:enqueue",
                "analytics:read",
                "analytics:export",
                "workflows:read",
                "workflows:write",
                "workflows:execute",
                "workflows:approve",
                "integrations:read",
                "integrations:manage",
                "integrations:execute",
            }
        ),
    ),
    DefaultRoleSpec(
        slug="department_manager",
        name="Department Manager",
        description="Manages assigned department operations, documents, and team tasks.",
        permissions=frozenset(
            {
                "organization:read",
                "users:read",
                "memberships:read",
                "departments:read",
                "departments:manage",
                "operations:read",
                "operations:write",
                "documents:read",
                "documents:write",
                "ai:invoke",
                "jobs:read",
                "jobs:enqueue",
                "workflows:read",
                "workflows:write",
                "workflows:execute",
                "workflows:approve",
                "integrations:read",
                "integrations:execute",
            }
        ),
    ),
    DefaultRoleSpec(
        slug="finance_manager",
        name="Finance Manager",
        description="Manages ledgers, invoices, budgets, and financial approvals.",
        permissions=frozenset(
            {
                "organization:read",
                "departments:read",
                "finance:read",
                "finance:write",
                "finance:approve",
                "documents:read",
                "documents:write",
                "audit:read",
                "ai:invoke",
                "jobs:read",
            }
        ),
    ),
    DefaultRoleSpec(
        slug="hr_manager",
        name="HR Manager",
        description="Manages employee directory, onboarding, and department rosters.",
        permissions=frozenset(
            {
                "organization:read",
                "users:read",
                "memberships:read",
                "departments:read",
                "departments:manage",
                "hr:read",
                "hr:write",
                "documents:read",
                "documents:write",
                "ai:invoke",
            }
        ),
    ),
    DefaultRoleSpec(
        slug="sales_manager",
        name="Sales Manager",
        description="Manages CRM accounts, revenue pipeline, and marketing alignment.",
        permissions=frozenset(
            {
                "organization:read",
                "departments:read",
                "crm:read",
                "crm:write",
                "marketing:read",
                "support:read",
                "documents:read",
                "ai:invoke",
            }
        ),
    ),
    DefaultRoleSpec(
        slug="employee",
        name="Employee",
        description="Least-privilege baseline access for standard organization members.",
        permissions=frozenset(
            {
                "organization:read",
                "departments:read",
                "documents:read",
                "ai:invoke",
            }
        ),
    ),
)


async def ensure_permission_catalog(session: AsyncSession) -> None:
    existing_codes = set((await session.execute(select(Permission.code))).scalars().all())
    for spec in PERMISSION_CATALOG:
        if spec.code not in existing_codes:
            session.add(
                Permission(code=spec.code, module=spec.module, description=spec.description)
            )
    await session.flush()


async def seed_organization_roles(
    session: AsyncSession,
    organization_id: str,
) -> dict[str, Role]:
    await ensure_permission_catalog(session)
    seeded: dict[str, Role] = {}
    for spec in DEFAULT_ROLE_SPECS:
        role = Role(
            organization_id=organization_id,
            slug=spec.slug,
            name=spec.name,
            description=spec.description,
            is_system=True,
        )
        session.add(role)
        await session.flush()
        for perm_code in sorted(spec.permissions):
            session.add(
                RolePermission(
                    organization_id=organization_id,
                    role_id=role.id,
                    permission_code=perm_code,
                )
            )
        seeded[spec.slug] = role
    await session.flush()
    return seeded
