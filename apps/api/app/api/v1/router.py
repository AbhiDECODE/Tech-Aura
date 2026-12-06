from fastapi import APIRouter, Depends

from app.api.deps import enforce_rate_limit
from app.api.v1 import (
    ai,
    audit_logs,
    departments,
    documents,
    health,
    jobs,
    memberships,
    organizations,
    roles,
    users,
)
from app.modules.ai_agents.router import router as ai_platform_router
from app.modules.analytics.router import router as analytics_router
from app.modules.integrations.router import router as integrations_router
from app.modules.workflows.router import router as workflows_router
from app.modules.crm.router import router as crm_router
from app.modules.finance.router import router as finance_router
from app.modules.hr.router import router as hr_router
from app.modules.marketing.router import router as marketing_router
from app.modules.operations.router import router as operations_router
from app.modules.support.router import router as support_router

api_router = APIRouter()
api_router.include_router(health.router)

protected_deps = [Depends(enforce_rate_limit)]
api_router.include_router(organizations.router, dependencies=protected_deps)
api_router.include_router(users.router, dependencies=protected_deps)
api_router.include_router(memberships.router, dependencies=protected_deps)
api_router.include_router(roles.router, dependencies=protected_deps)
api_router.include_router(departments.router, dependencies=protected_deps)
api_router.include_router(audit_logs.router, dependencies=protected_deps)
api_router.include_router(documents.router, dependencies=protected_deps)
api_router.include_router(jobs.router, dependencies=protected_deps)
api_router.include_router(ai.router, dependencies=protected_deps)

# Business Modules A-G
api_router.include_router(hr_router, dependencies=protected_deps)
api_router.include_router(finance_router, dependencies=protected_deps)
api_router.include_router(crm_router, dependencies=protected_deps)
api_router.include_router(marketing_router, dependencies=protected_deps)
api_router.include_router(operations_router, dependencies=protected_deps)
api_router.include_router(support_router, dependencies=protected_deps)
api_router.include_router(analytics_router, dependencies=protected_deps)
api_router.include_router(ai_platform_router, dependencies=protected_deps)
api_router.include_router(workflows_router, dependencies=protected_deps)
api_router.include_router(integrations_router, dependencies=protected_deps)
