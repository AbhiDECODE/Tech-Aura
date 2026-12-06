'use client';

import { BarChart3, Download, Plus } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { ApiConnectionBar } from '@/components/modules/api-connection-bar';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { ExpenseBarChart } from '@/components/ui/charts';
import { DataTable } from '@/components/ui/data-table';
import { Input, Select } from '@/components/ui/input';
import { Modal } from '@/components/ui/modal';
import { useAppState } from '@/context/app-state-context';
import { ApiClientError, apiRequest } from '@/lib/api-client';

interface KpiSummary {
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

interface SavedReportRow {
  id: string;
  name: string;
  report_type: string;
  created_at: string;
}

export default function AnalyticsPage() {
  const { pushToast } = useAppState();
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);
  const [deptFilter, setDeptFilter] = useState('');

  const [kpis, setKpis] = useState<KpiSummary | null>(null);
  const [deptAnalytics, setDeptAnalytics] = useState<DeptAnalyticsRow[]>([]);
  const [reports, setReports] = useState<SavedReportRow[]>([]);

  const [modalOpen, setModalOpen] = useState(false);
  const [reportName, setReportName] = useState('');
  const [reportType, setReportType] = useState('department_breakdown');

  const loadAll = useCallback(async () => {
    setLoading(true);
    setApiError(null);
    try {
      const kpiUrl = deptFilter
        ? `/api/v1/analytics/kpis?department_id=${encodeURIComponent(deptFilter)}`
        : '/api/v1/analytics/kpis';
      const [k, d, r] = await Promise.all([
        apiRequest<KpiSummary>(kpiUrl),
        apiRequest<DeptAnalyticsRow[]>('/api/v1/analytics/departments'),
        apiRequest<SavedReportRow[]>('/api/v1/analytics/reports'),
      ]);
      setKpis(k);
      setDeptAnalytics(d);
      setReports(r);
    } catch (err) {
      setApiError(
        err instanceof ApiClientError ? `${err.code}: ${err.message}` : 'Backend API unreachable.',
      );
    } finally {
      setLoading(false);
    }
  }, [deptFilter]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const exportCsv = async () => {
    try {
      const csv = await apiRequest<string>('/api/v1/analytics/export');
      const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'techaura-department-analytics.csv';
      link.click();
      URL.revokeObjectURL(url);
      pushToast('Exported CSV analytics report', 'success');
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Export failed', 'danger');
    }
  };

  const createReport = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest('/api/v1/analytics/reports', {
      method: 'POST',
      body: JSON.stringify({
        name: reportName,
        report_type: reportType,
        filters: deptFilter ? { department_id: deptFilter } : {},
      }),
    });
    setReportName('');
    setModalOpen(false);
    pushToast('Saved analytics report definition', 'success');
    await loadAll();
  };

  const chartData = deptAnalytics.map((d) => ({
    label: d.department_name,
    amount: Math.round(d.expenses_logged / 1000),
    budget: Math.max(1, Math.round(d.budget_allocated / 1000)),
    tone: 'blue' as const,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Enterprise Analytics</h1>
          <p className="text-sm text-slate-400">
            Live cross-module KPIs, department analytics, data filters, saved reports &amp; CSV
            export.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Select
            value={deptFilter}
            onChange={(e) => setDeptFilter(e.target.value)}
            aria-label="Filter by department"
            className="w-48"
          >
            <option value="">All Departments</option>
            {deptAnalytics.map((d) => (
              <option key={d.department_id} value={d.department_id}>
                {d.department_name}
              </option>
            ))}
          </Select>
          <Button size="sm" variant="outline" onClick={() => setModalOpen(true)}>
            <Plus className="h-4 w-4" /> Save Report
          </Button>
          <Button size="sm" onClick={() => void exportCsv()}>
            <Download className="h-4 w-4" /> Export CSV
          </Button>
        </div>
      </div>

      <ApiConnectionBar error={apiError} onRefresh={() => void loadAll()} loading={loading} />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Total Invoiced</CardDescription>
            <CardTitle className="text-2xl text-blue-400">
              ${(kpis?.invoices_total ?? 0).toLocaleString()}
            </CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>CRM Pipeline</CardDescription>
            <CardTitle className="text-2xl text-violet-400">
              ${(kpis?.pipeline_value ?? 0).toLocaleString()}
            </CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Employees / Projects</CardDescription>
            <CardTitle className="text-2xl text-white">
              {kpis?.employees_count ?? 0} / {kpis?.active_projects ?? 0}
            </CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Open Support Tickets</CardDescription>
            <CardTitle className="text-2xl text-amber-300">{kpis?.open_tickets ?? 0}</CardTitle>
          </CardHeader>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <BarChart3 className="h-4 w-4 text-blue-400" /> Department Spend vs. Budget ($k)
            </CardTitle>
          </CardHeader>
          <CardContent>
            {chartData.length === 0 ? (
              <p className="text-xs text-slate-500">
                No department budget or expense data persisted yet.
              </p>
            ) : (
              <ExpenseBarChart data={chartData} />
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-7">
          <CardHeader>
            <CardTitle>Department Breakdown</CardTitle>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={deptAnalytics}
              rowKey={(r) => r.department_id}
              loading={loading}
              columns={[
                { key: 'department_code', label: 'Code' },
                { key: 'department_name', label: 'Department' },
                { key: 'employee_count', label: 'Employees', align: 'right' },
                { key: 'project_count', label: 'Projects', align: 'right' },
                {
                  key: 'budget_allocated',
                  label: 'Budget',
                  align: 'right',
                  render: (r) => `$${r.budget_allocated.toLocaleString()}`,
                },
              ]}
            />
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Saved Reports ({reports.length})</CardTitle>
        </CardHeader>
        <CardContent>
          <DataTable
            rows={reports}
            rowKey={(r) => r.id}
            loading={loading}
            columns={[
              { key: 'name', label: 'Report Name' },
              { key: 'report_type', label: 'Type' },
              { key: 'created_at', label: 'Created' },
            ]}
          />
        </CardContent>
      </Card>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Save Analytics Report">
        <form onSubmit={createReport} className="space-y-3">
          <Input
            value={reportName}
            onChange={(e) => setReportName(e.target.value)}
            placeholder="Report title"
            required
          />
          <Select value={reportType} onChange={(e) => setReportType(e.target.value)}>
            <option value="department_breakdown">Department Breakdown</option>
            <option value="executive_kpi">Executive KPI</option>
            <option value="finance_cashflow">Finance Cashflow</option>
            <option value="crm_pipeline">CRM Pipeline</option>
          </Select>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Save Report</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
