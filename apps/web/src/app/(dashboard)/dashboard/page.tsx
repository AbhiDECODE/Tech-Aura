'use client';

import Link from 'next/link';
import { StatusPill } from '@techaura/ui';
import {
  Activity,
  ArrowUpRight,
  Check,
  DollarSign,
  FolderKanban,
  Flame,
  Sparkles,
  TrendingUp,
  Users,
  X,
} from 'lucide-react';
import { useState } from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { ExpenseBarChart, RevenueExpenseAreaChart } from '@/components/ui/charts';
import { useAppState } from '@/context/app-state-context';
import {
  AI_RECOMMENDATIONS,
  DEPARTMENT_PERFORMANCE,
  PROJECT_STATUS_ITEMS,
  RECENT_ACTIVITY,
} from '@/data/os-data';

export default function ExecutiveDashboardPage() {
  const { activeOrg, approvals, decideApproval, setCeoDrawerOpen } = useAppState();
  const [range, setRange] = useState<'6M' | '3M'>('6M');

  const chartSeries =
    range === '3M' ? activeOrg.financialSeries.slice(-3) : activeOrg.financialSeries;
  const pendingApprovals = approvals.filter((a) => a.status === 'Pending');

  return (
    <div className="space-y-6">
      {/* Header + AI CEO Entry Point */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2">
            <StatusPill tone="info">{activeOrg.name}</StatusPill>
            <StatusPill tone="success">All Systems Nominal</StatusPill>
          </div>
          <h1 className="mt-2 font-display text-2xl font-bold tracking-tight text-white sm:text-3xl">
            Executive Command Overview
          </h1>
          <p className="text-sm text-slate-400">
            Unified financial, operational, people, and AI agent telemetry for {activeOrg.region}.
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

      {/* KPI Cards */}
      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardDescription>Monthly Recurring Revenue</CardDescription>
            <DollarSign className="h-4 w-4 text-blue-400" />
          </CardHeader>
          <CardContent>
            <div className="font-display text-2xl font-bold text-white">${activeOrg.mrrK}k</div>
            <div className="mt-1 flex items-center gap-1.5 text-xs text-emerald-400">
              <TrendingUp className="h-3.5 w-3.5" /> +12.4% vs prior month
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardDescription>Monthly Burn &amp; Runway</CardDescription>
            <Flame className="h-4 w-4 text-amber-400" />
          </CardHeader>
          <CardContent>
            <div className="font-display text-2xl font-bold text-white">${activeOrg.burnK}k</div>
            <div className="mt-1 text-xs text-slate-400">
              <span className="text-emerald-400">{activeOrg.runwayMonths} months</span> cash runway
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardDescription>Active CRM Pipeline</CardDescription>
            <Activity className="h-4 w-4 text-violet-400" />
          </CardHeader>
          <CardContent>
            <div className="font-display text-2xl font-bold text-white">
              ${activeOrg.pipelineK.toLocaleString()}k
            </div>
            <div className="mt-1 text-xs text-violet-300">Weighted 68% enterprise close</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardDescription>Workforce &amp; AI Efficiency</CardDescription>
            <Users className="h-4 w-4 text-emerald-400" />
          </CardHeader>
          <CardContent>
            <div className="font-display text-2xl font-bold text-white">
              {activeOrg.headcount} FTEs
            </div>
            <div className="mt-1 text-xs text-emerald-400">
              ${activeOrg.aiSavingsK}k/mo saved via AI agents
            </div>
          </CardContent>
        </Card>
      </section>

      {/* Revenue + Expense Charts */}
      <section className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Revenue vs. Operating Expenses</CardTitle>
              <CardDescription>
                Monthly trajectory ($ thousands) for {activeOrg.name}
              </CardDescription>
            </div>
            <div className="flex rounded-lg border border-slate-800 bg-slate-950/80 p-0.5 text-xs">
              {(['3M', '6M'] as const).map((r) => (
                <button
                  key={r}
                  type="button"
                  onClick={() => setRange(r)}
                  className={`rounded-md px-2.5 py-1 font-medium transition ${
                    range === r ? 'bg-blue-600/30 text-blue-200' : 'text-slate-400 hover:text-white'
                  }`}
                >
                  {r}
                </button>
              ))}
            </div>
          </CardHeader>
          <CardContent>
            <RevenueExpenseAreaChart data={chartSeries} />
          </CardContent>
        </Card>

        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle>Department Expense vs. Budget</CardTitle>
            <CardDescription>Current billing cycle allocation ($k)</CardDescription>
          </CardHeader>
          <CardContent>
            <ExpenseBarChart data={activeOrg.departmentExpenses} />
          </CardContent>
        </Card>
      </section>

      {/* Department Performance & Project Status */}
      <section className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-6">
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Department Performance</CardTitle>
              <CardDescription>OKR attainment &amp; operational efficiency index</CardDescription>
            </div>
            <Button asChild variant="ghost" size="sm">
              <Link href="/dashboard/operations">View Ops</Link>
            </Button>
          </CardHeader>
          <CardContent className="space-y-3">
            {DEPARTMENT_PERFORMANCE.map((dept) => (
              <div
                key={dept.id}
                className="flex items-center justify-between rounded-lg border border-slate-800/80 bg-slate-950/40 px-3.5 py-2.5"
              >
                <div>
                  <div className="text-sm font-medium text-white">{dept.department}</div>
                  <div className="text-xs text-slate-400">Lead: {dept.lead}</div>
                </div>
                <div className="flex items-center gap-4">
                  <div className="text-right">
                    <div className="text-xs font-semibold text-white">{dept.okrProgress}% OKR</div>
                    <div className="text-[11px] text-slate-400">
                      Efficiency {dept.efficiencyScore}
                    </div>
                  </div>
                  <Badge
                    variant={
                      dept.status === 'Exceeding'
                        ? 'emerald'
                        : dept.status === 'Watch'
                          ? 'amber'
                          : 'default'
                    }
                  >
                    {dept.status}
                  </Badge>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card className="lg:col-span-6">
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Strategic Project Status</CardTitle>
              <CardDescription>Cross-functional delivery milestones</CardDescription>
            </div>
            <FolderKanban className="h-4 w-4 text-slate-400" />
          </CardHeader>
          <CardContent className="space-y-3.5">
            {PROJECT_STATUS_ITEMS.map((proj) => (
              <div key={proj.id} className="space-y-1.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-medium text-white">{proj.name}</span>
                  <div className="flex items-center gap-2">
                    <span className="text-slate-400">Due {proj.dueDate}</span>
                    <Badge
                      variant={
                        proj.health === 'Completed'
                          ? 'emerald'
                          : proj.health === 'At Risk'
                            ? 'amber'
                            : 'default'
                      }
                    >
                      {proj.health}
                    </Badge>
                  </div>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-slate-900">
                  <div
                    className={`h-full rounded-full ${
                      proj.health === 'At Risk'
                        ? 'bg-amber-500'
                        : proj.health === 'Completed'
                          ? 'bg-emerald-500'
                          : 'bg-blue-500'
                    }`}
                    style={{ width: `${proj.progress}%` }}
                  />
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      </section>

      {/* Pending Approvals + AI Recommendations + Recent Activity */}
      <section className="grid gap-6 lg:grid-cols-12">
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
              <p className="rounded-lg border border-dashed border-slate-800 p-4 text-center text-xs text-slate-400">
                All pending governance items resolved.
              </p>
            ) : (
              pendingApprovals.map((item) => (
                <div
                  key={item.id}
                  className="space-y-2 rounded-lg border border-slate-800/80 bg-slate-950/50 p-3"
                >
                  <div className="flex items-start justify-between gap-2">
                    <span className="text-xs font-semibold text-white">{item.title}</span>
                    <Badge variant={item.risk === 'High' ? 'amber' : 'secondary'}>
                      {item.risk}
                    </Badge>
                  </div>
                  <div className="text-[11px] text-slate-400">
                    {item.module} · {item.amountOrImpact}
                  </div>
                  <div className="flex gap-2 pt-1">
                    <Button
                      size="sm"
                      variant="emerald"
                      className="h-7 flex-1 text-xs"
                      onClick={() => decideApproval(item.id, 'Approved')}
                    >
                      <Check className="h-3.5 w-3.5" /> Approve
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      className="h-7 flex-1 text-xs"
                      onClick={() => decideApproval(item.id, 'Rejected')}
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
            <CardTitle>AI Recommendations</CardTitle>
            <CardDescription>Prioritized cross-module optimizations</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {AI_RECOMMENDATIONS.map((rec) => (
              <div
                key={rec.id}
                className="space-y-1.5 rounded-lg border border-violet-500/20 bg-violet-950/15 p-3"
              >
                <div className="flex items-start justify-between gap-2">
                  <span className="text-xs font-semibold text-white">{rec.title}</span>
                  <Badge variant="violet">{rec.confidence}%</Badge>
                </div>
                <p className="text-[11px] text-slate-400">{rec.rationale}</p>
                <div className="flex items-center justify-between pt-1 text-[11px]">
                  <span className="font-medium text-emerald-400">{rec.impact}</span>
                  <Link
                    href={rec.targetRoute}
                    className="inline-flex items-center gap-0.5 text-blue-400 hover:underline"
                  >
                    Inspect <ArrowUpRight className="h-3 w-3" />
                  </Link>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card className="lg:col-span-4">
          <CardHeader>
            <CardTitle>Recent Activity</CardTitle>
            <CardDescription>Audit &amp; agent event stream</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {RECENT_ACTIVITY.map((entry) => (
              <div
                key={entry.id}
                className="border-l-2 border-blue-500/40 pl-3 text-xs leading-relaxed"
              >
                <div className="flex items-center justify-between text-slate-400">
                  <span className="font-medium text-blue-300">{entry.actor}</span>
                  <span>{entry.timestamp}</span>
                </div>
                <p className="mt-0.5 text-slate-200">{entry.action}</p>
              </div>
            ))}
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
