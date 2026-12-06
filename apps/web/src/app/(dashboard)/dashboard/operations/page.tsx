'use client';

import { Activity, Check, Plus, X } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { ApiConnectionBar } from '@/components/modules/api-connection-bar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { DataTable } from '@/components/ui/data-table';
import { Input, Select } from '@/components/ui/input';
import { Modal } from '@/components/ui/modal';
import { useAppState } from '@/context/app-state-context';
import { ApiClientError, apiRequest } from '@/lib/api-client';

interface ProjectRow {
  id: string;
  name: string;
  due_date: string;
  status: string;
  progress_percent: number;
}

interface MilestoneRow {
  id: string;
  project_id: string;
  title: string;
  due_date: string;
  status: string;
}

interface TaskRow {
  id: string;
  project_id: string;
  title: string;
  estimated_hours: number;
  priority: string;
  status: string;
}

interface WorkloadRow {
  user_id: string;
  open_tasks: number;
  total_estimated_hours: number;
  total_allocation_percent: number;
}

interface ApprovalRow {
  id: string;
  title: string;
  module: string;
  risk_level: string;
  status: string;
}

const TABS = ['Projects & Progress', 'Tasks', 'Milestones', 'Workload', 'Approvals'] as const;

export default function OperationsPage() {
  const { pushToast } = useAppState();
  const [tab, setTab] = useState<(typeof TABS)[number]>('Projects & Progress');
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);

  const [projects, setProjects] = useState<ProjectRow[]>([]);
  const [milestones, setMilestones] = useState<MilestoneRow[]>([]);
  const [tasks, setTasks] = useState<TaskRow[]>([]);
  const [workload, setWorkload] = useState<WorkloadRow[]>([]);
  const [approvals, setApprovals] = useState<ApprovalRow[]>([]);

  const [modalKind, setModalKind] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [title, setTitle] = useState('');
  const [dueDate, setDueDate] = useState('2026-12-31');
  const [selectedProjId, setSelectedProjId] = useState('');
  const [hours, setHours] = useState('4');

  const loadAll = useCallback(async () => {
    setLoading(true);
    setApiError(null);
    try {
      const [p, m, t, w, a] = await Promise.all([
        apiRequest<ProjectRow[]>('/api/v1/operations/projects'),
        apiRequest<MilestoneRow[]>('/api/v1/operations/milestones'),
        apiRequest<TaskRow[]>('/api/v1/operations/tasks'),
        apiRequest<WorkloadRow[]>('/api/v1/operations/workload'),
        apiRequest<ApprovalRow[]>('/api/v1/operations/approvals'),
      ]);
      setProjects(p);
      setMilestones(m);
      setTasks(t);
      setWorkload(w);
      setApprovals(a);
      if (p[0] && !selectedProjId) setSelectedProjId(p[0].id);
    } catch (err) {
      setApiError(
        err instanceof ApiClientError ? `${err.code}: ${err.message}` : 'Backend API unreachable.',
      );
    } finally {
      setLoading(false);
    }
  }, [selectedProjId]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const submitForm = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    try {
      if (modalKind === 'project') {
        await apiRequest('/api/v1/operations/projects', {
          method: 'POST',
          body: JSON.stringify({ name: title, due_date: dueDate }),
        });
      } else if (modalKind === 'milestone') {
        await apiRequest('/api/v1/operations/milestones', {
          method: 'POST',
          body: JSON.stringify({ project_id: selectedProjId, title, due_date: dueDate }),
        });
      } else if (modalKind === 'task') {
        await apiRequest('/api/v1/operations/tasks', {
          method: 'POST',
          body: JSON.stringify({
            project_id: selectedProjId,
            title,
            estimated_hours: Number(hours),
          }),
        });
      } else if (modalKind === 'approval') {
        await apiRequest('/api/v1/operations/approvals', {
          method: 'POST',
          body: JSON.stringify({ title, module: 'Operations', risk_level: 'medium' }),
        });
      }
      pushToast('Operations record persisted', 'success');
      setModalKind(null);
      setTitle('');
      await loadAll();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Request failed');
    }
  };

  const toggleTaskDone = async (task: TaskRow) => {
    const next = task.status === 'done' ? 'todo' : 'done';
    await apiRequest(`/api/v1/operations/tasks/${task.id}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status: next }),
    });
    pushToast(`Task marked ${next}`, 'info');
    await loadAll();
  };

  const decideApproval = async (id: string, status: 'approved' | 'rejected') => {
    await apiRequest(`/api/v1/operations/approvals/${id}/decision`, {
      method: 'PATCH',
      body: JSON.stringify({ status, decision_note: `Marked ${status}` }),
    });
    pushToast(`Approval ${status}`, status === 'approved' ? 'success' : 'warning');
    await loadAll();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Operations Delivery</h1>
          <p className="text-sm text-slate-400">
            Projects, tasks, milestones, workload management, progress tracking &amp; approvals.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button size="sm" onClick={() => setModalKind('project')}>
            <Plus className="h-4 w-4" /> Project
          </Button>
          <Button size="sm" variant="outline" onClick={() => setModalKind('task')}>
            <Plus className="h-4 w-4" /> Task
          </Button>
          <Button size="sm" variant="outline" onClick={() => setModalKind('approval')}>
            <Plus className="h-4 w-4" /> Approval
          </Button>
        </div>
      </div>

      <ApiConnectionBar error={apiError} onRefresh={() => void loadAll()} loading={loading} />

      <div className="grid gap-4 sm:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Projects</CardDescription>
            <CardTitle className="text-2xl text-white">{projects.length}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Tasks</CardDescription>
            <CardTitle className="text-2xl text-blue-400">{tasks.length}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Milestones</CardDescription>
            <CardTitle className="text-2xl text-violet-400">{milestones.length}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Pending Approvals</CardDescription>
            <CardTitle className="text-2xl text-amber-300">
              {approvals.filter((a) => a.status === 'pending').length}
            </CardTitle>
          </CardHeader>
        </Card>
      </div>

      <div className="flex flex-wrap gap-1.5 border-b border-slate-800 pb-3">
        {TABS.map((t) => (
          <button
            key={t}
            type="button"
            onClick={() => setTab(t)}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
              tab === t
                ? 'bg-blue-600/25 text-blue-200 border border-blue-500/40'
                : 'text-slate-400 hover:bg-slate-900 hover:text-white'
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === 'Projects & Progress' && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Activity className="h-4 w-4 text-emerald-400" /> Projects
            </CardTitle>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={projects}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'name', label: 'Project' },
                { key: 'due_date', label: 'Due Date' },
                {
                  key: 'progress_percent',
                  label: 'Progress',
                  align: 'right',
                  render: (r) => `${r.progress_percent}%`,
                },
                { key: 'status', label: 'Status' },
              ]}
            />
          </CardContent>
        </Card>
      )}

      {tab === 'Tasks' && (
        <Card>
          <CardHeader>
            <CardTitle>Tasks</CardTitle>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={tasks}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'title', label: 'Task' },
                { key: 'priority', label: 'Priority' },
                { key: 'estimated_hours', label: 'Hours', align: 'right' },
                {
                  key: 'status',
                  label: 'Status',
                  render: (r) => (
                    <div className="flex items-center gap-2">
                      <Badge variant={r.status === 'done' ? 'emerald' : 'secondary'}>
                        {r.status}
                      </Badge>
                      <Button size="sm" variant="outline" onClick={() => void toggleTaskDone(r)}>
                        {r.status === 'done' ? 'Reopen' : 'Complete'}
                      </Button>
                    </div>
                  ),
                },
              ]}
            />
          </CardContent>
        </Card>
      )}

      {tab === 'Milestones' && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Milestones</CardTitle>
            <Button size="sm" onClick={() => setModalKind('milestone')}>
              <Plus className="h-3.5 w-3.5" /> Add Milestone
            </Button>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={milestones}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'title', label: 'Milestone' },
                { key: 'due_date', label: 'Target Date' },
                { key: 'status', label: 'Status' },
              ]}
            />
          </CardContent>
        </Card>
      )}

      {tab === 'Workload' && (
        <Card>
          <CardHeader>
            <CardTitle>Team Workload</CardTitle>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={workload}
              rowKey={(r) => r.user_id}
              loading={loading}
              columns={[
                { key: 'user_id', label: 'User ID' },
                { key: 'open_tasks', label: 'Open Tasks', align: 'right' },
                { key: 'total_estimated_hours', label: 'Est. Hours', align: 'right' },
                {
                  key: 'total_allocation_percent',
                  label: 'Allocation %',
                  align: 'right',
                  render: (r) => `${r.total_allocation_percent}%`,
                },
              ]}
            />
          </CardContent>
        </Card>
      )}

      {tab === 'Approvals' && (
        <Card>
          <CardHeader>
            <CardTitle>Operations Approvals</CardTitle>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={approvals}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'title', label: 'Request' },
                { key: 'module', label: 'Module' },
                { key: 'risk_level', label: 'Risk' },
                {
                  key: 'status',
                  label: 'Action',
                  render: (r) => (
                    <div className="flex items-center gap-2">
                      <Badge variant={r.status === 'approved' ? 'emerald' : 'amber'}>
                        {r.status}
                      </Badge>
                      {r.status === 'pending' && (
                        <>
                          <Button
                            size="sm"
                            variant="emerald"
                            onClick={() => void decideApproval(r.id, 'approved')}
                          >
                            <Check className="h-3 w-3" />
                          </Button>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => void decideApproval(r.id, 'rejected')}
                          >
                            <X className="h-3 w-3" />
                          </Button>
                        </>
                      )}
                    </div>
                  ),
                },
              ]}
            />
          </CardContent>
        </Card>
      )}

      <Modal
        open={modalKind !== null}
        onClose={() => {
          setModalKind(null);
          setFormError(null);
        }}
        title={`Create ${modalKind ?? ''}`}
      >
        <form onSubmit={submitForm} className="space-y-3">
          {(modalKind === 'milestone' || modalKind === 'task') && (
            <Select
              value={selectedProjId}
              onChange={(e) => setSelectedProjId(e.target.value)}
              required
            >
              <option value="">Select project</option>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </Select>
          )}
          <Input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Name / Title"
            required
          />
          {(modalKind === 'project' || modalKind === 'milestone') && (
            <Input type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
          )}
          {modalKind === 'task' && (
            <Input
              type="number"
              value={hours}
              onChange={(e) => setHours(e.target.value)}
              placeholder="Estimated hours"
            />
          )}
          {formError && <p className="text-xs text-rose-300">{formError}</p>}
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setModalKind(null)}>
              Cancel
            </Button>
            <Button type="submit">Save</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
