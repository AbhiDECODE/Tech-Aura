'use client';

import { Bot, Pause, Play, Plus } from 'lucide-react';
import { useState } from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { DataTable, type ColumnDef } from '@/components/ui/data-table';
import { Input, Select, Textarea } from '@/components/ui/input';
import { Modal } from '@/components/ui/modal';
import { useAppState } from '@/context/app-state-context';
import type { AgentDefinition } from '@/data/os-data';

export default function AiAgentsPage() {
  const { agents, toggleAgentStatus, addAgent } = useAppState();
  const [modalOpen, setModalOpen] = useState(false);
  const [name, setName] = useState('');
  const [department, setDepartment] = useState<AgentDefinition['department']>('Operations');
  const [provider, setProvider] = useState<AgentDefinition['provider']>('openai');
  const [description, setDescription] = useState('');
  const [error, setError] = useState<string | null>(null);

  const columns: ColumnDef<AgentDefinition>[] = [
    {
      key: 'name',
      label: 'Agent',
      render: (row) => (
        <div>
          <div className="font-medium text-white">{row.name}</div>
          <div className="text-xs text-slate-400">{row.description}</div>
        </div>
      ),
    },
    { key: 'department', label: 'Department' },
    {
      key: 'provider',
      label: 'Model Route',
      render: (row) => (
        <span className="font-mono text-xs text-blue-300">
          {row.provider}/{row.model}
        </span>
      ),
    },
    { key: 'runsToday', label: 'Runs Today', align: 'right' },
    {
      key: 'successRate',
      label: 'Success',
      align: 'right',
      render: (row) => <span className="text-emerald-400">{row.successRate}%</span>,
    },
    {
      key: 'status',
      label: 'State',
      render: (row) => (
        <div className="flex items-center gap-2">
          <Badge variant={row.status === 'Active' ? 'emerald' : 'amber'}>{row.status}</Badge>
          <Button
            size="sm"
            variant="ghost"
            onClick={() => toggleAgentStatus(row.id)}
            aria-label={`Toggle ${row.name}`}
          >
            {row.status === 'Active' ? (
              <Pause className="h-3.5 w-3.5" />
            ) : (
              <Play className="h-3.5 w-3.5" />
            )}
          </Button>
        </div>
      ),
    },
  ];

  const createAgent = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (name.trim().length < 3) {
      setError('Agent name must be at least 3 characters.');
      return;
    }
    if (description.trim().length < 10) {
      setError('Provide a concise capability description (10+ characters).');
      return;
    }
    const modelMap: Record<AgentDefinition['provider'], string> = {
      openai: 'gpt-4o-mini',
      anthropic: 'claude-3-5-sonnet-latest',
      gemini: 'gemini-2.5-flash',
      mock: 'techaura-mock-v1',
    };
    addAgent({
      name: name.trim(),
      department,
      provider,
      model: modelMap[provider],
      status: 'Active',
      description: description.trim(),
    });
    setName('');
    setDescription('');
    setModalOpen(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">AI Agent Workforce</h1>
          <p className="text-sm text-slate-400">
            Configure autonomous department agents with provider routing and run governance.
          </p>
        </div>
        <Button onClick={() => setModalOpen(true)}>
          <Plus className="h-4 w-4" /> Deploy New Agent
        </Button>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Active Agents</CardDescription>
            <CardTitle className="text-2xl text-white">
              {agents.filter((a) => a.status === 'Active').length} / {agents.length}
            </CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Total Runs Today</CardDescription>
            <CardTitle className="text-2xl text-blue-400">
              {agents.reduce((s, a) => s + a.runsToday, 0)}
            </CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Avg Execution Reliability</CardDescription>
            <CardTitle className="text-2xl text-emerald-400">98.6%</CardTitle>
          </CardHeader>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Bot className="h-4 w-4 text-violet-400" /> Deployed Agents
          </CardTitle>
        </CardHeader>
        <CardContent>
          <DataTable
            rows={agents}
            columns={columns}
            rowKey={(r) => r.id}
            searchPlaceholder="Search agents..."
            filterKey="status"
            filterOptions={[
              { label: 'Active', value: 'Active' },
              { label: 'Paused', value: 'Paused' },
            ]}
          />
        </CardContent>
      </Card>

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Deploy AI Agent"
        description="Register a new tenant-scoped agent definition (frontend preview state)."
      >
        <form onSubmit={createAgent} className="space-y-4">
          <div className="space-y-1.5">
            <label htmlFor="agentName" className="text-xs font-medium text-slate-300">
              Agent Name
            </label>
            <Input
              id="agentName"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Procurement Contract Reviewer"
            />
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <label htmlFor="agentDept" className="text-xs font-medium text-slate-300">
                Department
              </label>
              <Select
                id="agentDept"
                value={department}
                onChange={(e) => setDepartment(e.target.value as AgentDefinition['department'])}
              >
                <option value="Operations">Operations</option>
                <option value="Finance">Finance</option>
                <option value="Revenue">Revenue</option>
                <option value="HR">HR</option>
                <option value="Support">Support</option>
              </Select>
            </div>
            <div className="space-y-1.5">
              <label htmlFor="agentProv" className="text-xs font-medium text-slate-300">
                Provider
              </label>
              <Select
                id="agentProv"
                value={provider}
                onChange={(e) => setProvider(e.target.value as AgentDefinition['provider'])}
              >
                <option value="openai">OpenAI</option>
                <option value="anthropic">Anthropic</option>
                <option value="gemini">Gemini</option>
                <option value="mock">Mock</option>
              </Select>
            </div>
          </div>
          <div className="space-y-1.5">
            <label htmlFor="agentDesc" className="text-xs font-medium text-slate-300">
              Mandate &amp; Guardrails
            </label>
            <Textarea
              id="agentDesc"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Reviews SaaS renewal quotes against approved spend thresholds."
            />
          </div>
          {error && (
            <p role="alert" className="text-xs text-rose-300">
              {error}
            </p>
          )}
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Deploy Agent</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
