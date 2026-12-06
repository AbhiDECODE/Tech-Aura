import type { CategoryBarPoint, MonthlyFinancialPoint } from '@/components/ui/charts';

export interface OrganizationProfile {
  id: string;
  name: string;
  slug: string;
  plan: 'Enterprise' | 'Growth' | 'Starter';
  region: string;
  mrrK: number;
  burnK: number;
  runwayMonths: number;
  headcount: number;
  pipelineK: number;
  aiSavingsK: number;
  financialSeries: readonly MonthlyFinancialPoint[];
  departmentExpenses: readonly CategoryBarPoint[];
}

export const INITIAL_ORGANIZATIONS: readonly OrganizationProfile[] = [
  {
    id: 'org_techaura',
    name: 'Tech Aura Corp',
    slug: 'techaura-corp',
    plan: 'Enterprise',
    region: 'US-East',
    mrrK: 482,
    burnK: 214,
    runwayMonths: 28,
    headcount: 142,
    pipelineK: 1840,
    aiSavingsK: 64,
    financialSeries: [
      { month: 'Jul', revenue: 340, expenses: 245 },
      { month: 'Aug', revenue: 368, expenses: 238 },
      { month: 'Sep', revenue: 392, expenses: 230 },
      { month: 'Oct', revenue: 425, expenses: 225 },
      { month: 'Nov', revenue: 456, expenses: 218 },
      { month: 'Dec', revenue: 482, expenses: 214 },
    ],
    departmentExpenses: [
      { label: 'Engineering & AI', amount: 88, budget: 95, tone: 'blue' },
      { label: 'Go-To-Market', amount: 64, budget: 60, tone: 'amber' },
      { label: 'Operations & Cloud', amount: 38, budget: 45, tone: 'violet' },
      { label: 'People & G&A', amount: 24, budget: 30, tone: 'emerald' },
    ],
  },
  {
    id: 'org_auralabs',
    name: 'Aura Labs EU',
    slug: 'aura-labs-eu',
    plan: 'Growth',
    region: 'EU-Central',
    mrrK: 215,
    burnK: 118,
    runwayMonths: 19,
    headcount: 58,
    pipelineK: 790,
    aiSavingsK: 29,
    financialSeries: [
      { month: 'Jul', revenue: 148, expenses: 132 },
      { month: 'Aug', revenue: 162, expenses: 129 },
      { month: 'Sep', revenue: 176, expenses: 126 },
      { month: 'Oct', revenue: 189, expenses: 122 },
      { month: 'Nov', revenue: 204, expenses: 120 },
      { month: 'Dec', revenue: 215, expenses: 118 },
    ],
    departmentExpenses: [
      { label: 'Engineering & AI', amount: 48, budget: 50, tone: 'blue' },
      { label: 'Go-To-Market', amount: 34, budget: 38, tone: 'violet' },
      { label: 'Operations & Cloud', amount: 22, budget: 25, tone: 'emerald' },
      { label: 'People & G&A', amount: 14, budget: 18, tone: 'blue' },
    ],
  },
  {
    id: 'org_apex',
    name: 'Apex Ventures',
    slug: 'apex-ventures',
    plan: 'Starter',
    region: 'AP-South',
    mrrK: 96,
    burnK: 52,
    runwayMonths: 24,
    headcount: 24,
    pipelineK: 340,
    aiSavingsK: 14,
    financialSeries: [
      { month: 'Jul', revenue: 64, expenses: 58 },
      { month: 'Aug', revenue: 70, expenses: 56 },
      { month: 'Sep', revenue: 76, expenses: 55 },
      { month: 'Oct', revenue: 82, expenses: 54 },
      { month: 'Nov', revenue: 89, expenses: 53 },
      { month: 'Dec', revenue: 96, expenses: 52 },
    ],
    departmentExpenses: [
      { label: 'Engineering & AI', amount: 22, budget: 25, tone: 'blue' },
      { label: 'Go-To-Market', amount: 15, budget: 18, tone: 'violet' },
      { label: 'Operations & Cloud', amount: 9, budget: 12, tone: 'emerald' },
      { label: 'People & G&A', amount: 6, budget: 8, tone: 'blue' },
    ],
  },
];

export interface DepartmentPerformance {
  id: string;
  department: string;
  lead: string;
  okrProgress: number;
  efficiencyScore: number;
  status: 'On Track' | 'Watch' | 'Exceeding';
}

export const DEPARTMENT_PERFORMANCE: readonly DepartmentPerformance[] = [
  {
    id: 'dept_eng',
    department: 'Engineering & Platform',
    lead: 'Maya Lin',
    okrProgress: 92,
    efficiencyScore: 96,
    status: 'Exceeding',
  },
  {
    id: 'dept_rev',
    department: 'Revenue & CRM',
    lead: 'Marcus Vance',
    okrProgress: 84,
    efficiencyScore: 89,
    status: 'On Track',
  },
  {
    id: 'dept_mkt',
    department: 'Growth & Marketing',
    lead: 'Elena Rostova',
    okrProgress: 71,
    efficiencyScore: 78,
    status: 'Watch',
  },
  {
    id: 'dept_ops',
    department: 'Operations & Support',
    lead: 'Devon Brooks',
    okrProgress: 89,
    efficiencyScore: 94,
    status: 'Exceeding',
  },
];

export interface ProjectStatusItem {
  id: string;
  name: string;
  owner: string;
  progress: number;
  dueDate: string;
  health: 'Healthy' | 'At Risk' | 'Completed';
}

export const PROJECT_STATUS_ITEMS: readonly ProjectStatusItem[] = [
  {
    id: 'proj_rls',
    name: 'Multi-Region PostgreSQL RLS Hardening',
    owner: 'Platform Security',
    progress: 88,
    dueDate: 'Dec 18',
    health: 'Healthy',
  },
  {
    id: 'proj_q4rev',
    name: 'Enterprise Q4 Renewal Playbook',
    owner: 'Revenue Ops',
    progress: 64,
    dueDate: 'Dec 22',
    health: 'At Risk',
  },
  {
    id: 'proj_erp',
    name: 'Automated Month-End Close Pipeline',
    owner: 'Finance AI',
    progress: 100,
    dueDate: 'Dec 04',
    health: 'Completed',
  },
  {
    id: 'proj_onboarding',
    name: 'Unified Employee Self-Serve Portal',
    owner: 'People Ops',
    progress: 76,
    dueDate: 'Jan 09',
    health: 'Healthy',
  },
];

export interface ApprovalItem {
  id: string;
  title: string;
  module: 'Finance' | 'HR' | 'AI Agents' | 'Operations';
  requester: string;
  amountOrImpact: string;
  risk: 'Low' | 'Medium' | 'High';
  status: 'Pending' | 'Approved' | 'Rejected';
  submittedAt: string;
  note?: string;
}

export const INITIAL_APPROVALS: readonly ApprovalItem[] = [
  {
    id: 'apr_101',
    title: 'Annual AWS Reserved Compute Commitment',
    module: 'Finance',
    requester: 'Cloud FinOps Agent',
    amountOrImpact: '$42,000 / yr',
    risk: 'Medium',
    status: 'Pending',
    submittedAt: '14m ago',
  },
  {
    id: 'apr_102',
    title: 'Senior Staff ML Engineer Offer Approval',
    module: 'HR',
    requester: 'Maya Lin',
    amountOrImpact: '$215,000 base',
    risk: 'High',
    status: 'Pending',
    submittedAt: '1h ago',
  },
  {
    id: 'apr_103',
    title: 'Enable Autonomous Collections Follow-Up',
    module: 'AI Agents',
    requester: 'Finance Auditor Bot',
    amountOrImpact: '18 overdue accounts',
    risk: 'Medium',
    status: 'Pending',
    submittedAt: '3h ago',
  },
  {
    id: 'apr_104',
    title: 'SOC 2 Type II External Audit Retainer',
    module: 'Operations',
    requester: 'Devon Brooks',
    amountOrImpact: '$18,500 one-time',
    risk: 'Low',
    status: 'Approved',
    submittedAt: 'Yesterday',
  },
];

export interface NotificationItem {
  id: string;
  title: string;
  detail: string;
  module: string;
  time: string;
  read: boolean;
  tone: 'info' | 'success' | 'warning';
}

export const INITIAL_NOTIFICATIONS: readonly NotificationItem[] = [
  {
    id: 'not_1',
    title: 'Marketing CAC exceeded weekly guardrail',
    detail: 'Paid Search CPA rose 14% above target in US-East.',
    module: 'Marketing',
    time: '8m ago',
    read: false,
    tone: 'warning',
  },
  {
    id: 'not_2',
    title: 'Month-end ledger reconciliation complete',
    detail: 'Finance Auditor matched 1,248 transactions with 0 anomalies.',
    module: 'Finance',
    time: '32m ago',
    read: false,
    tone: 'success',
  },
  {
    id: 'not_3',
    title: '3 approvals awaiting executive sign-off',
    detail: 'AWS compute commitment, ML Engineer offer, and Collections agent.',
    module: 'Approvals',
    time: '1h ago',
    read: false,
    tone: 'info',
  },
];

export interface AIRecommendation {
  id: string;
  title: string;
  rationale: string;
  impact: string;
  confidence: number;
  targetRoute: string;
}

export const AI_RECOMMENDATIONS: readonly AIRecommendation[] = [
  {
    id: 'rec_1',
    title: 'Reallocate $12k from Paid Search to Partner Webinars',
    rationale: 'Partner cohorts show 2.4x higher 90-day pipeline conversion than generic search.',
    impact: '+$145k projected Q1 pipeline',
    confidence: 92,
    targetRoute: '/dashboard/marketing',
  },
  {
    id: 'rec_2',
    title: 'Pre-approve AWS Compute Savings Plan',
    rationale: 'Sustained API + worker utilization sits at 86% across 60 days.',
    impact: 'Saves $4,100 / month',
    confidence: 95,
    targetRoute: '/dashboard/approvals',
  },
  {
    id: 'rec_3',
    title: 'Escalate 2 Enterprise Trials with stalled onboarding',
    rationale: 'Telemetry indicates zero SSO activity in 6 days for Northstar & Helios.',
    impact: '$84k ARR retention',
    confidence: 88,
    targetRoute: '/dashboard/crm',
  },
];

export interface ActivityLogEntry {
  id: string;
  actor: string;
  action: string;
  module: string;
  timestamp: string;
}

export const RECENT_ACTIVITY: readonly ActivityLogEntry[] = [
  {
    id: 'act_1',
    actor: 'Finance Auditor Agent',
    action: 'Flagged duplicate SaaS invoice INV-2049 for review',
    module: 'Finance',
    timestamp: '10m ago',
  },
  {
    id: 'act_2',
    actor: 'Marcus Vance',
    action: 'Moved Northstar Systems ($120k) to Negotiation stage',
    module: 'CRM',
    timestamp: '41m ago',
  },
  {
    id: 'act_3',
    actor: 'HR Onboarding Bot',
    action: 'Provisioned workspace checklist for 2 new hires',
    module: 'HR',
    timestamp: '2h ago',
  },
  {
    id: 'act_4',
    actor: 'Devon Brooks',
    action: 'Published updated Vendor Security SOP v2.4',
    module: 'Operations',
    timestamp: '4h ago',
  },
];

export interface EmployeeRecord {
  id: string;
  name: string;
  email: string;
  role: string;
  department: 'Engineering' | 'Revenue' | 'Marketing' | 'Operations' | 'Finance';
  location: string;
  status: 'Active' | 'Onboarding' | 'On Leave';
}

export const INITIAL_EMPLOYEES: readonly EmployeeRecord[] = [
  {
    id: 'emp_1',
    name: 'Maya Lin',
    email: 'maya@techaura.dev',
    role: 'VP of Engineering',
    department: 'Engineering',
    location: 'San Francisco',
    status: 'Active',
  },
  {
    id: 'emp_2',
    name: 'Marcus Vance',
    email: 'marcus@techaura.dev',
    role: 'Head of Enterprise Sales',
    department: 'Revenue',
    location: 'New York',
    status: 'Active',
  },
  {
    id: 'emp_3',
    name: 'Elena Rostova',
    email: 'elena@techaura.dev',
    role: 'Director of Growth',
    department: 'Marketing',
    location: 'London',
    status: 'Active',
  },
  {
    id: 'emp_4',
    name: 'Devon Brooks',
    email: 'devon@techaura.dev',
    role: 'Operations Lead',
    department: 'Operations',
    location: 'Toronto',
    status: 'On Leave',
  },
  {
    id: 'emp_5',
    name: 'Priya Nair',
    email: 'priya@techaura.dev',
    role: 'Staff AI Systems Engineer',
    department: 'Engineering',
    location: 'Bengaluru',
    status: 'Onboarding',
  },
];

export interface InvoiceRecord {
  id: string;
  invoiceNumber: string;
  counterparty: string;
  category: 'Subscription' | 'Cloud Infra' | 'Advisory' | 'Enterprise Deal';
  amount: number;
  dueDate: string;
  status: 'Paid' | 'Pending' | 'Overdue';
}

export const INITIAL_INVOICES: readonly InvoiceRecord[] = [
  {
    id: 'inv_1',
    invoiceNumber: 'INV-2054',
    counterparty: 'Northstar Systems',
    category: 'Enterprise Deal',
    amount: 48000,
    dueDate: '2026-12-18',
    status: 'Pending',
  },
  {
    id: 'inv_2',
    invoiceNumber: 'INV-2053',
    counterparty: 'Helios BioLabs',
    category: 'Enterprise Deal',
    amount: 32500,
    dueDate: '2026-12-01',
    status: 'Overdue',
  },
  {
    id: 'inv_3',
    invoiceNumber: 'INV-2052',
    counterparty: 'Vanguard Retail Group',
    category: 'Subscription',
    amount: 19200,
    dueDate: '2026-11-28',
    status: 'Paid',
  },
  {
    id: 'inv_4',
    invoiceNumber: 'INV-2051',
    counterparty: 'CloudScale Compute',
    category: 'Cloud Infra',
    amount: 14600,
    dueDate: '2026-11-25',
    status: 'Paid',
  },
];

export interface DealRecord {
  id: string;
  account: string;
  owner: string;
  value: number;
  stage: 'Discovery' | 'Qualified' | 'Proposal' | 'Negotiation' | 'Closed Won';
  probability: number;
  closeDate: string;
}

export const INITIAL_DEALS: readonly DealRecord[] = [
  {
    id: 'deal_1',
    account: 'Northstar Systems',
    owner: 'Marcus Vance',
    value: 120000,
    stage: 'Negotiation',
    probability: 80,
    closeDate: '2026-12-20',
  },
  {
    id: 'deal_2',
    account: 'Kestrel Aerospace',
    owner: 'Marcus Vance',
    value: 240000,
    stage: 'Proposal',
    probability: 60,
    closeDate: '2027-01-14',
  },
  {
    id: 'deal_3',
    account: 'Aether Logistics',
    owner: 'Sora Takahashi',
    value: 78000,
    stage: 'Qualified',
    probability: 40,
    closeDate: '2027-01-28',
  },
  {
    id: 'deal_4',
    account: 'Meridian Health',
    owner: 'Sora Takahashi',
    value: 95000,
    stage: 'Closed Won',
    probability: 100,
    closeDate: '2026-12-02',
  },
];

export interface CampaignRecord {
  id: string;
  name: string;
  channel: 'LinkedIn' | 'Search' | 'Webinars' | 'Lifecycle';
  spend: number;
  leads: number;
  roas: number;
  status: 'Active' | 'Paused' | 'Draft';
}

export const INITIAL_CAMPAIGNS: readonly CampaignRecord[] = [
  {
    id: 'cmp_1',
    name: 'AI Business OS Executive Roundtable',
    channel: 'Webinars',
    spend: 14000,
    leads: 184,
    roas: 4.8,
    status: 'Active',
  },
  {
    id: 'cmp_2',
    name: 'CFO Autonomous Close Search',
    channel: 'Search',
    spend: 22500,
    leads: 118,
    roas: 2.1,
    status: 'Active',
  },
  {
    id: 'cmp_3',
    name: 'Mid-Market RevOps Retargeting',
    channel: 'LinkedIn',
    spend: 9800,
    leads: 76,
    roas: 3.3,
    status: 'Paused',
  },
];

export interface AgentDefinition {
  id: string;
  name: string;
  department: 'Finance' | 'Revenue' | 'HR' | 'Support' | 'Operations';
  provider: 'openai' | 'anthropic' | 'gemini' | 'mock';
  model: string;
  status: 'Active' | 'Paused';
  runsToday: number;
  successRate: number;
  description: string;
}

export const INITIAL_AGENTS: readonly AgentDefinition[] = [
  {
    id: 'agt_fin',
    name: 'Finance Auditor',
    department: 'Finance',
    provider: 'anthropic',
    model: 'claude-3-5-sonnet-latest',
    status: 'Active',
    runsToday: 42,
    successRate: 99.2,
    description: 'Reconciles ledger entries, flags anomalies, and drafts close summaries.',
  },
  {
    id: 'agt_rev',
    name: 'RevOps Forecaster',
    department: 'Revenue',
    provider: 'openai',
    model: 'gpt-4o-mini',
    status: 'Active',
    runsToday: 19,
    successRate: 96.8,
    description: 'Scores CRM deal velocity and surfaces stalled enterprise trials.',
  },
  {
    id: 'agt_sup',
    name: 'Support Triage Copilot',
    department: 'Support',
    provider: 'gemini',
    model: 'gemini-2.5-flash',
    status: 'Active',
    runsToday: 116,
    successRate: 98.4,
    description: 'Classifies inbound tickets and prepares grounded SLA draft replies.',
  },
  {
    id: 'agt_hr',
    name: 'HR Onboarding Concierge',
    department: 'HR',
    provider: 'mock',
    model: 'techaura-mock-v1',
    status: 'Paused',
    runsToday: 5,
    successRate: 100,
    description: 'Orchestrates day-one IT checklists and compliance policy acknowledgements.',
  },
];
