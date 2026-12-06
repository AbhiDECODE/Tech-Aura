'use client';

import { Activity, Bot, Plus, Settings2 } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { ApiConnectionBar } from '@/components/modules/api-connection-bar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { DataTable } from '@/components/ui/data-table';
import { Input, Select, Textarea } from '@/components/ui/input';
import { Modal } from '@/components/ui/modal';
import { useAppState } from '@/context/app-state-context';
import { ApiClientError, apiRequest } from '@/lib/api-client';

interface AgentConfigRow {
  id: string;
  agent_key: string;
  display_name: string;
  description: string;
  provider: 'mock' | 'openai' | 'anthropic' | 'gemini';
  model: string;
  temperature: number;
  max_tokens: number;
  timeout_seconds: number;
  max_retries: number;
  system_prompt: string;
  allowed_tools: string[];
  is_enabled: boolean;
}

interface ExecutionLogRow {
  id: string;
  intent: string;
  selected_agent_key: string;
  provider: string;
  model: string;
  status: string;
  total_tokens: number;
  estimated_cost_usd: number;
  latency_ms: number;
  attempts: number;
  error_code: string | null;
  created_at: string;
}

interface AgentRunRow {
  id: string;
  provider: string;
  model: string;
  status: string;
  job_id: string | null;
  prompt_summary: string;
  result_summary: string | null;
  created_at: string;
}

export default function AiAgentsPage() {
  const { pushToast } = useAppState();
  const [agents, setAgents] = useState<AgentConfigRow[]>([]);
  const [executions, setExecutions] = useState<ExecutionLogRow[]>([]);
  const [runs, setRuns] = useState<AgentRunRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);

  const [editingAgent, setEditingAgent] = useState<AgentConfigRow | null>(null);
  const [editProvider, setEditProvider] = useState<'mock' | 'openai' | 'anthropic' | 'gemini'>(
    'mock',
  );
  const [editModel, setEditModel] = useState('');
  const [editTimeout, setEditTimeout] = useState('30');
  const [editRetries, setEditRetries] = useState('2');
  const [editPrompt, setEditPrompt] = useState('');

  const [modalOpen, setModalOpen] = useState(false);
  const [provider, setProvider] = useState<'mock' | 'openai' | 'anthropic' | 'gemini'>('mock');
  const [model, setModel] = useState('');
  const [prompt, setPrompt] = useState('');
  const [formError, setFormError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setApiError(null);
    try {
      const [agentData, execData, runData] = await Promise.all([
        apiRequest<AgentConfigRow[]>('/api/v1/ai-platform/agents'),
        apiRequest<ExecutionLogRow[]>('/api/v1/ai-platform/executions'),
        apiRequest<AgentRunRow[]>('/api/v1/jobs/agent-runs'),
      ]);
      setAgents(agentData);
      setExecutions(execData);
      setRuns(runData);
    } catch (err) {
      setApiError(
        err instanceof ApiClientError ? `${err.code}: ${err.message}` : 'Backend API unreachable.',
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const openAgentEditor = (agent: AgentConfigRow) => {
    setEditingAgent(agent);
    setEditProvider(agent.provider);
    setEditModel(agent.model);
    setEditTimeout(String(agent.timeout_seconds));
    setEditRetries(String(agent.max_retries));
    setEditPrompt(agent.system_prompt);
  };

  const saveAgentConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingAgent) return;
    try {
      await apiRequest(`/api/v1/ai-platform/agents/${editingAgent.agent_key}`, {
        method: 'PATCH',
        body: JSON.stringify({
          provider: editProvider,
          model: editModel.trim(),
          timeout_seconds: Number(editTimeout),
          max_retries: Number(editRetries),
          system_prompt: editPrompt.trim(),
        }),
      });
      pushToast(`Updated ${editingAgent.display_name}`, 'success');
      setEditingAgent(null);
      await loadAll();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Agent update failed', 'danger');
    }
  };

  const enqueueRun = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    if (prompt.trim().length < 3) {
      setFormError('Prompt must be at least 3 characters.');
      return;
    }
    try {
      await apiRequest('/api/v1/jobs/agent-runs', {
        method: 'POST',
        body: JSON.stringify({
          prompt: prompt.trim(),
          provider,
          model: model.trim() || null,
        }),
      });
      pushToast('Agent job enqueued to Redis ARQ worker', 'success');
      setPrompt('');
      setModel('');
      setModalOpen(false);
      await loadAll();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Enqueue failed');
    }
  };

  const totalTokens = executions.reduce((acc, row) => acc + row.total_tokens, 0);
  const totalCost = executions.reduce((acc, row) => acc + row.estimated_cost_usd, 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">
            Multi-Agent Fleet &amp; Telemetry
          </h1>
          <p className="text-sm text-slate-400">
            Configure all 9 TECH AURA agents, inspect token/cost executions, and dispatch Redis ARQ
            background jobs.
          </p>
        </div>
        <Button onClick={() => setModalOpen(true)}>
          <Plus className="h-4 w-4" /> Enqueue Background Run
        </Button>
      </div>

      <ApiConnectionBar error={apiError} onRefresh={() => void loadAll()} loading={loading} />

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Registered Agents</CardDescription>
            <CardTitle className="text-2xl text-white">{agents.length}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Total Tokens Consumed</CardDescription>
            <CardTitle className="text-2xl text-blue-400">{totalTokens}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Estimated Spend (USD)</CardDescription>
            <CardTitle className="text-2xl text-emerald-400">${totalCost.toFixed(5)}</CardTitle>
          </CardHeader>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Bot className="h-4 w-4 text-violet-400" /> 9-Agent Catalog &amp; Model Policies
          </CardTitle>
          <CardDescription>
            Each agent operates strictly inside its allowlisted toolset and tenant boundary
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 md:grid-cols-3">
            {agents.map((agent) => (
              <div
                key={agent.id}
                className="flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-900/60 p-4"
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-white">{agent.display_name}</span>
                    <Badge variant={agent.is_enabled ? 'emerald' : 'danger'}>
                      {agent.is_enabled ? 'Active' : 'Disabled'}
                    </Badge>
                  </div>
                  <p className="mt-1 text-xs text-slate-400">{agent.description}</p>
                  <p className="mt-2 font-mono text-[11px] text-blue-300">
                    {agent.provider}/{agent.model} · timeout {agent.timeout_seconds}s · retries{' '}
                    {agent.max_retries}
                  </p>
                  <p className="mt-1 text-[11px] text-slate-400">
                    Tools ({agent.allowed_tools.length}):{' '}
                    {agent.allowed_tools.slice(0, 3).join(', ')}
                    {agent.allowed_tools.length > 3 ? '...' : ''}
                  </p>
                </div>
                <Button
                  size="sm"
                  variant="outline"
                  className="mt-3 w-full"
                  onClick={() => openAgentEditor(agent)}
                >
                  <Settings2 className="h-3.5 w-3.5" /> Configure Policy
                </Button>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-blue-400" /> Orchestration Execution Logs
          </CardTitle>
        </CardHeader>
        <CardContent>
          <DataTable
            rows={executions}
            rowKey={(r) => r.id}
            loading={loading}
            searchPlaceholder="Search agent, intent, status..."
            filterKey="status"
            filterOptions={[
              { label: 'Completed', value: 'completed' },
              { label: 'Awaiting Approval', value: 'awaiting_approval' },
              { label: 'Blocked', value: 'blocked' },
              { label: 'Timeout', value: 'timeout' },
            ]}
            columns={[
              { key: 'selected_agent_key', label: 'Agent' },
              { key: 'intent', label: 'Intent' },
              {
                key: 'provider',
                label: 'Model',
                render: (r) => (
                  <span className="font-mono text-xs">
                    {r.provider}/{r.model}
                  </span>
                ),
              },
              {
                key: 'total_tokens',
                label: 'Tokens / Cost',
                render: (r) => (
                  <span className="text-xs">
                    {r.total_tokens} · ${r.estimated_cost_usd.toFixed(5)}
                  </span>
                ),
              },
              {
                key: 'status',
                label: 'Status',
                render: (r) => (
                  <Badge
                    variant={
                      r.status === 'completed'
                        ? 'emerald'
                        : r.status === 'awaiting_approval'
                          ? 'amber'
                          : 'danger'
                    }
                  >
                    {r.status}
                  </Badge>
                ),
              },
            ]}
          />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Background ARQ Agent Runs</CardTitle>
        </CardHeader>
        <CardContent>
          <DataTable
            rows={runs}
            rowKey={(r) => r.id}
            loading={loading}
            searchPlaceholder="Search job IDs or summaries..."
            columns={[
              {
                key: 'job_id',
                label: 'Job ID',
                render: (r) => <span className="font-mono text-xs">{r.job_id ?? r.id}</span>,
              },
              { key: 'prompt_summary', label: 'Prompt Summary' },
              {
                key: 'status',
                label: 'Status',
                render: (r) => (
                  <Badge variant={r.status === 'completed' ? 'emerald' : 'amber'}>{r.status}</Badge>
                ),
              },
            ]}
          />
        </CardContent>
      </Card>

      <Modal
        open={Boolean(editingAgent)}
        onClose={() => setEditingAgent(null)}
        title={`Configure ${editingAgent?.display_name ?? 'Agent'}`}
        description="Customize model provider, timeout/retry policy, and system instructions."
      >
        <form onSubmit={saveAgentConfig} className="space-y-4">
          <Select
            value={editProvider}
            onChange={(e) =>
              setEditProvider(e.target.value as 'mock' | 'openai' | 'anthropic' | 'gemini')
            }
          >
            <option value="mock">mock</option>
            <option value="openai">openai</option>
            <option value="anthropic">anthropic</option>
            <option value="gemini">gemini</option>
          </Select>
          <Input
            value={editModel}
            onChange={(e) => setEditModel(e.target.value)}
            placeholder="Model ID"
          />
          <div className="grid grid-cols-2 gap-3">
            <Input
              type="number"
              min={2}
              max={120}
              value={editTimeout}
              onChange={(e) => setEditTimeout(e.target.value)}
              placeholder="Timeout (s)"
            />
            <Input
              type="number"
              min={0}
              max={5}
              value={editRetries}
              onChange={(e) => setEditRetries(e.target.value)}
              placeholder="Max retries"
            />
          </div>
          <Textarea rows={4} value={editPrompt} onChange={(e) => setEditPrompt(e.target.value)} />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="ghost" onClick={() => setEditingAgent(null)}>
              Cancel
            </Button>
            <Button type="submit">Save Configuration</Button>
          </div>
        </form>
      </Modal>

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Enqueue Background Agent Job"
        description="Creates an agent_runs record and pushes to Redis queue."
      >
        <form onSubmit={enqueueRun} className="space-y-4">
          <Select
            value={provider}
            onChange={(e) =>
              setProvider(e.target.value as 'mock' | 'openai' | 'anthropic' | 'gemini')
            }
          >
            <option value="mock">mock (deterministic)</option>
            <option value="openai">openai</option>
            <option value="anthropic">anthropic</option>
            <option value="gemini">gemini</option>
          </Select>
          <Input
            placeholder="Optional model override"
            value={model}
            onChange={(e) => setModel(e.target.value)}
          />
          <Textarea
            placeholder="Prompt instructions for worker execution..."
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
          />
          {formError && <p className="text-xs text-rose-300">{formError}</p>}
          <div className="flex justify-end gap-2">
            <Button type="button" variant="ghost" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Enqueue Run</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
