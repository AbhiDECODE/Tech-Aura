from __future__ import annotations

from app.domain.models import (  # noqa: F401
    AgentRun,
    AuditLog,
    Base,
    Department,
    Document,
    Organization,
    OrganizationMembership,
    Permission,
    Role,
    RolePermission,
    User,
)
from app.modules.analytics.models import AnalyticsReport  # noqa: F401
from app.modules.crm.models import (  # noqa: F401
    CrmContact,
    CrmDeal,
    CrmFollowUp,
    CrmInteraction,
    CrmLead,
    CrmPipeline,
    CrmQuotation,
)
from app.modules.finance.models import (  # noqa: F401
    FinBudget,
    FinCustomer,
    FinExpense,
    FinInvoice,
    FinPayment,
    FinVendor,
)
from app.modules.hr.models import (  # noqa: F401
    HrAttendanceRecord,
    HrCandidate,
    HrEmployee,
    HrEmployeeDocument,
    HrJobOpening,
    HrLeaveRequest,
    HrPayrollRecord,
    HrPerformanceReview,
)
from app.modules.marketing.models import (  # noqa: F401
    MktAsset,
    MktCampaign,
    MktContentItem,
    MktEmailCampaign,
)
from app.modules.operations.models import (  # noqa: F401
    OpsApproval,
    OpsMilestone,
    OpsProject,
    OpsTask,
    OpsTeamAssignment,
)
from app.modules.support.models import (  # noqa: F401
    SupEscalation,
    SupKbArticle,
    SupTicket,
    SupTicketMessage,
)
