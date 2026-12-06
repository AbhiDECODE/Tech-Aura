'use client';

import Link from 'next/link';
import { StatusPill } from '@techaura/ui';
import { Activity, Check, DollarSign, FolderKanban, Flame, Sparkles, Users, X } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { ApiConnectionBar } from '@/components/modules/api-connection-bar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { ExpenseBarChart } from '@/components/ui/charts';
import { useAppState, type ApiOrganizationContext } from '@/context/app-state-context';
import { ApiClientError, apiRequest } from '@/lib/api-client';

interface KpiResponse {
  employees_count: number;
  departments_count: number;
  invoices_total: number;
  expenses_total: number;
  pipeline_value: number;
  active_campaigns: number;
  active_projects: number;
  open_tickets: number;
}

interface DeptAnalyticsRow {
  department_id: string;
  department_code: string;
  department_name: string;
  employee_count: number;
  project_count: number;
  budget_allocated: number;
  expenses_logged: number;
}

interface FinanceSummary {
  accounts_receivable_total: number;
  accounts_payable_total: number;
  cash_inflow_total: number;
  cash_outflow_total: number;
  net_cash_flow: number;
}

interface ProjectRow {
  id: string;
  name: string;
  due_date: string;
  status: string;
  progress_percent: number;
}

interface ApprovalRow {
  id: string;
  title: string;
  module: string;
  risk_level: string;
  status: string;
}

interface AuditLogRow {
  id: string;
  actor_user_id: string;
  action: string;
  resource_type: string;
  created_at: string;
}

export default function ExecutiveDashboardPage() {
  const { activeOrg, orgContext, refreshWorkspace, setCeoDrawerOpen, pushToast } = useAppState();
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);

  const [kpis, setKpis] = useState<KpiResponse | null>(null);
  const [deptRows, setDeptRows] = useState<DeptAnalyticsRow[]>([]);
  const [finSummary, setFinSummary] = useState<FinanceSummary | null>(null);
  const [projects, setProjects] = useState<ProjectRow[]>([]);
  const [approvals, setApprovals] = useState<ApprovalRow[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogRow[]>([]);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setApiError(null);
    try {
      const ctx =
        orgContext ?? (await apiRequest<ApiOrganizationContext>('/api/v1/organizations/context'));
      const perms = new Set(ctx.permissions);

      const [k, d, f, p, a, l] = await Promise.all([
        perms.has('analytics:read') ? apiRequest<KpiResponse>('/api/v1/analytics/kpis') : null,
        perms.has('analytics:read')
          ? apiRequest<DeptAnalyticsRow[]>('/api/v1/analytics/departments')
          : [],
        perms.has('finance:read') ? apiRequest<FinanceSummary>('/api/v1/finance/summary') : null,
        perms.has('operations:read') ? apiRequest<ProjectRow[]>('/api/v1/operations/projects') : [],
        perms.has('operations:read')
          ? apiRequest<ApprovalRow[]>('/api/v1/operations/approvals')
          : [],
        perms.has('audit:read') ? apiRequest<AuditLogRow[]>('/api/v1/audit-logs?limit=6') : [],
      ]);

      setKpis(k);
      setDeptRows(d);
      setFinSummary(f);
      setProjects(p);
      setApprovals(a);
      setAuditLogs(l);
    } catch (err) {
      setApiError(
        err instanceof ApiClientError ? `${err.code}: ${err.message}` : 'Backend API unreachable.',
      );
    } finally {
      setLoading(false);
    }
  }, [orgContext]);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const decideApproval = async (id: string, status: 'approved' | 'rejected') => {
    try {
      await apiRequest(`/api/v1/operations/approvals/${id}/decision`, {
        method: 'PATCH',
        body: JSON.stringify({ status, decision_note: `Decided from Executive Dashboard` }),
      });
      pushToast(`Approval ${status}`, status === 'approved' ? 'success' : 'warning');
      await refreshWorkspace();
      await loadDashboard();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Decision failed', 'danger');
    }
  };

  const pendingApprovals = approvals.filter((a) => a.status === 'pending');
  const chartData = deptRows.map((d) => ({
    label: d.department_name,
    amount: Math.round(d.expenses_logged / 1000),
    budget: Math.max(1, Math.round(d.budget_allocated / 1000)),
    tone: 'blue' as const,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2">
            <StatusPill tone="info">{activeOrg?.name ?? 'No Workspace Loaded'}</StatusPill>
            {orgContext && <StatusPill tone="success">Role: {orgContext.role_slug}</StatusPill>}
          </div>
          <h1 className="mt-2 font-display text-2xl font-bold tracking-tight text-white sm:text-3xl">
            Executive Command Overview
          </h1>
          <p className="text-sm text-slate-400">
            Live database telemetry aggregated from HR, Finance, CRM, Operations, Support, and Audit
            Logs.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Button variant="outline" asChild size="sm">
            <Link href="/dashboard/analytics">Full Analytics</Link>
          </Button>
          <Button variant="violet" onClick={() => setCeoDrawerOpen(true)}>
            <Sparkles className="h-4 w-4" /> Ask AI CEO Assistant
          </Button>
        </div>
      </div>

      <ApiConnectionBar error={apiError} onRefresh={() => void loadDashboard()} loading={loading} />

      {/* KPI Cards */}
      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardDescription>Total Invoiced / AR</CardDescription>
            <DollarSign className="h-4 w-4 text-blue-400" />
          </CardHeader>
          <CardContent>
            <div className="font-display text-2xl font-bold text-white">
              ${(kpis?.invoices_total ?? 0).toLocaleString()}
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Open AR: ${(finSummary?.accounts_receivable_total ?? 0).toLocaleString()}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardDescription>Net Cash Flow &amp; AP</CardDescription>
            <Flame className="h-4 w-4 text-amber-400" />
          </CardHeader>
          <CardContent>
            <div className="font-display text-2xl font-bold text-white">
              ${(finSummary?.net_cash_flow ?? 0).toLocaleString()}
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Open AP: ${(finSummary?.accounts_payable_total ?? 0).toLocaleString()}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardDescription>CRM Pipeline Value</CardDescription>
            <Activity className="h-4 w-4 text-violet-400" />
          </CardHeader>
          <CardContent>
            <div className="font-display text-2xl font-bold text-white">
              ${(kpis?.pipeline_value ?? 0).toLocaleString()}
            </div>
            <p className="mt-1 text-xs text-violet-300">
              {kpis?.active_campaigns ?? 0} active campaigns
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardDescription>Employees &amp; Projects</CardDescription>
            <Users className="h-4 w-4 text-emerald-400" />
          </CardHeader>
          <CardContent>
            <div className="font-display text-2xl font-bold text-white">
              {kpis?.employees_count ?? 0} FTEs
            </div>
            <p className="mt-1 text-xs text-emerald-400">
              {kpis?.active_projects ?? 0} projects · {kpis?.open_tickets ?? 0} open tickets
            </p>
          </CardContent>
        </Card>
      </section>

      {/* Department Spend Chart & Department Performance */}
      <section className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-6">
          <CardHeader>
            <CardTitle>Department Expense vs. Budget ($k)</CardTitle>
            <CardDescription>Computed from `fin_budgets` and `fin_expenses`</CardDescription>
          </CardHeader>
          <CardContent>
            {chartData.length === 0 ? (
              <p className="text-xs text-slate-500">
                No department budgets or expenses recorded yet.
              </p>
            ) : (
              <ExpenseBarChart data={chartData} />
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-6">
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Department Overview</CardTitle>
              <CardDescription>Headcount and active projects per department</CardDescription>
            </div>
            <Button asChild variant="ghost" size="sm">
              <Link href="/dashboard/hr">Manage</Link>
            </Button>
          </CardHeader>
          <CardContent className="space-y-3">
            {deptRows.length === 0 ? (
              <p className="text-xs text-slate-500">No departments created yet.</p>
            ) : (
              deptRows.map((dept) => (
                <div
                  key={dept.department_id}
                  className="flex items-center justify-between rounded-lg border border-slate-800/80 bg-slate-950/40 px-3.5 py-2.5"
                >
                  <div>
                    <div className="text-sm font-medium text-white">{dept.department_name}</div>
                    <div className="text-xs text-slate-400">Code: {dept.department_code}</div>
                  </div>
                  <div className="flex items-center gap-3 text-xs">
                    <Badge variant="default">{dept.employee_count} staff</Badge>
                    <Badge variant="violet">{dept.project_count} projects</Badge>
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </section>

      {/* Projects + Pending Approvals + Recent Audit Activity */}
      <section className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-4">
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Project Status</CardTitle>
              <CardDescription>Live task completion ratios</CardDescription>
            </div>
            <FolderKanban className="h-4 w-4 text-slate-400" />
          </CardHeader>
          <CardContent className="space-y-3.5">
            {projects.length === 0 ? (
              <p className="text-xs text-slate-500">No projects persisted yet.</p>
            ) : (
              projects.slice(0, 5).map((proj) => (
                <div key={proj.id} className="space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-white">{proj.name}</span>
                    <span className="text-slate-400">{proj.progress_percent}%</span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-slate-900">
                    <div
                      className="h-full rounded-full bg-blue-500"
                      style={{ width: `${proj.progress_percent}%` }}
                    />
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-4">
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Pending Approvals</CardTitle>
              <CardDescription>{pendingApprovals.length} waiting sign-off</CardDescription>
            </div>
            <Button asChild variant="ghost" size="sm">
              <Link href="/dashboard/approvals">Queue</Link>
            </Button>
          </CardHeader>
          <CardContent className="space-y-3">
            {pendingApprovals.length === 0 ? (
              <p className="text-xs text-slate-500">No pending approvals in database.</p>
            ) : (
              pendingApprovals.slice(0, 4).map((item) => (
                <div
                  key={item.id}
                  className="space-y-2 rounded-lg border border-slate-800/80 bg-slate-950/50 p-3"
                >
                  <div className="flex items-start justify-between gap-2">
                    <span className="text-xs font-semibold text-white">{item.title}</span>
                    <Badge variant={item.risk_level === 'high' ? 'amber' : 'secondary'}>
                      {item.risk_level}
                    </Badge>
                  </div>
                  <div className="text-[11px] text-slate-400">{item.module}</div>
                  <div className="flex gap-2 pt-1">
                    <Button
                      size="sm"
                      variant="emerald"
                      className="h-7 flex-1 text-xs"
                      onClick={() => void decideApproval(item.id, 'approved')}
                    >
                      <Check className="h-3.5 w-3.5" /> Approve
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      className="h-7 flex-1 text-xs"
                      onClick={() => void decideApproval(item.id, 'rejected')}
                    >
                      <X className="h-3.5 w-3.5" /> Reject
                    </Button>
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-4">
          <CardHeader>
            <CardTitle>Recent Audit Activity</CardTitle>
            <CardDescription>Immutable `audit_logs` stream</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {auditLogs.length === 0 ? (
              <p className="text-xs text-slate-500">No audit events loaded.</p>
            ) : (
              auditLogs.map((entry) => (
                <div
                  key={entry.id}
                  className="border-l-2 border-blue-500/40 pl-3 text-xs leading-relaxed"
                >
                  <div className="flex items-center justify-between text-slate-400">
                    <span className="font-medium text-blue-300">{entry.action}</span>
                    <span>{new Date(entry.created_at).toLocaleTimeString()}</span>
                  </div>
                  <p className="mt-0.5 text-slate-300">Resource: {entry.resource_type}</p>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
