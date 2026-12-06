'use client';

import {
  addEdge,
  Background,
  type Connection,
  Controls,
  type Edge,
  Handle,
  MiniMap,
  type Node,
  type NodeProps,
  Position,
  ReactFlow,
  ReactFlowProvider,
  useEdgesState,
  useNodesState,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { StatusPill } from '@techaura/ui';
import {
  Bell,
  Bot,
  CalendarClock,
  CheckCircle2,
  Database,
  Flag,
  GitBranch,
  Globe,
  History,
  Layers,
  Mail,
  Play,
  Plus,
  RefreshCw,
  Save,
  ShieldAlert,
  Sliders,
  Sparkles,
  StopCircle,
  Timer,
  Trash2,
  Webhook,
  Workflow,
  XCircle,
} from 'lucide-react';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { ApiConnectionBar } from '@/components/modules/api-connection-bar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input, Select, Textarea } from '@/components/ui/input';
import { useAppState } from '@/context/app-state-context';
import { ApiClientError, apiRequest } from '@/lib/api-client';

export type AuraNodeType =
  | 'manual_trigger'
  | 'schedule_trigger'
  | 'webhook_trigger'
  | 'database_event_trigger'
  | 'conditional_branch'
  | 'ai_agent'
  | 'api_request'
  | 'email_action'
  | 'notification'
  | 'delay'
  | 'human_approval'
  | 'data_transformation'
  | 'end_workflow';

interface NodeCatalogItem {
  type: AuraNodeType;
  label: string;
  category: 'Trigger' | 'Logic' | 'AI & Integration' | 'Governance';
  defaultConfig: Record<string, unknown>;
}

const NODE_CATALOG: NodeCatalogItem[] = [
  { type: 'manual_trigger', label: 'Manual Trigger', category: 'Trigger', defaultConfig: {} },
  {
    type: 'schedule_trigger',
    label: 'Schedule Trigger',
    category: 'Trigger',
    defaultConfig: { cron: '*/15 * * * *' },
  },
  { type: 'webhook_trigger', label: 'Webhook Trigger', category: 'Trigger', defaultConfig: {} },
  {
    type: 'database_event_trigger',
    label: 'Database Event Trigger',
    category: 'Trigger',
    defaultConfig: { event_name: 'finance.invoice.created' },
  },
  {
    type: 'conditional_branch',
    label: 'Conditional Branch',
    category: 'Logic',
    defaultConfig: { field: 'data.amount', operator: 'gte', value: 5000 },
  },
  {
    type: 'data_transformation',
    label: 'Data Transformation',
    category: 'Logic',
    defaultConfig: {
      operations: [{ op: 'pick', source: 'trigger.amount', target: 'amount' }],
    },
  },
  {
    type: 'delay',
    label: 'Delay',
    category: 'Logic',
    defaultConfig: { delay_seconds: 1 },
  },
  {
    type: 'ai_agent',
    label: 'AI Agent',
    category: 'AI & Integration',
    defaultConfig: {
      agent_key: 'aura_orchestrator',
      prompt_template: 'Analyze trigger payload: {{trigger}}',
      include_rag: true,
    },
  },
  {
    type: 'api_request',
    label: 'API Request',
    category: 'AI & Integration',
    defaultConfig: { method: 'POST', url: 'https://api.example.com/webhooks', timeout_seconds: 10 },
  },
  {
    type: 'email_action',
    label: 'Email Action',
    category: 'AI & Integration',
    defaultConfig: {
      to: 'ops@techaura.dev',
      subject: 'AURAFLOW Notification',
      body: 'Event processed for {{data}}',
    },
  },
  {
    type: 'notification',
    label: 'Notification',
    category: 'AI & Integration',
    defaultConfig: { channel: 'executive-alerts', message: 'Workflow update triggered.' },
  },
  {
    type: 'human_approval',
    label: 'Human Approval',
    category: 'Governance',
    defaultConfig: {
      title: 'Approve sensitive workflow action',
      required_permission: 'workflows:approve',
    },
  },
  {
    type: 'end_workflow',
    label: 'End Workflow',
    category: 'Governance',
    defaultConfig: { output_template: 'Completed cleanly.' },
  },
];

const TRIGGER_SET = new Set<AuraNodeType>([
  'manual_trigger',
  'schedule_trigger',
  'webhook_trigger',
  'database_event_trigger',
]);

interface WorkflowNodeDto {
  id: string;
  type: AuraNodeType;
  label: string;
  position: { x: number; y: number };
  config: Record<string, unknown>;
}

interface WorkflowEdgeDto {
  id: string;
  source: string;
  target: string;
  source_handle?: string | null;
  label?: string | null;
}

interface WorkflowVersionDto {
  id: string;
  workflow_id: string;
  version_number: number;
  nodes: WorkflowNodeDto[];
  edges: WorkflowEdgeDto[];
  settings: {
    max_attempts: number;
    backoff_base_seconds: number;
    timeout_seconds: number;
  };
  created_at: string;
}

interface WorkflowDto {
  id: string;
  name: string;
  slug: string;
  description: string;
  trigger_type: string;
  schedule_cron: string | null;
  is_active: boolean;
  latest_version_number: number;
  active_version: WorkflowVersionDto | null;
  webhook_token?: string | null;
}

interface ExecutionStepDto {
  id: string;
  node_id: string;
  node_type: string;
  node_label: string;
  attempt: number;
  status: string;
  duration_ms: number;
  error_message: string | null;
  output: Record<string, unknown>;
}

interface ExecutionDto {
  id: string;
  workflow_id: string;
  trigger_type: string;
  idempotency_key: string;
  status: string;
  current_node_id: string | null;
  attempt: number;
  max_attempts: number;
  error_message: string | null;
  created_at: string;
  step_logs: ExecutionStepDto[];
}

interface ApprovalDto {
  id: string;
  execution_id: string;
  node_id: string;
  title: string;
  required_permission: string;
  status: string;
  created_at: string;
}

interface DeadLetterDto {
  id: string;
  execution_id: string;
  workflow_id: string;
  last_node_id: string | null;
  failure_reason: string;
  attempts: number;
  resolved: boolean;
  created_at: string;
}

interface QuotaDto {
  period_ym: string;
  max_workflows: number;
  max_monthly_executions: number;
  executions_used: number;
  workflows_count: number;
}

interface AuraNodeData extends Record<string, unknown> {
  nodeType: AuraNodeType;
  label: string;
  config: Record<string, unknown>;
}

function renderNodeIcon(nodeType: AuraNodeType) {
  const cls = 'h-4 w-4';
  switch (nodeType) {
    case 'manual_trigger':
      return <Play className={`${cls} text-emerald-400`} />;
    case 'schedule_trigger':
      return <CalendarClock className={`${cls} text-emerald-400`} />;
    case 'webhook_trigger':
      return <Webhook className={`${cls} text-emerald-400`} />;
    case 'database_event_trigger':
      return <Database className={`${cls} text-emerald-400`} />;
    case 'conditional_branch':
      return <GitBranch className={`${cls} text-amber-400`} />;
    case 'ai_agent':
      return <Bot className={`${cls} text-violet-400`} />;
    case 'api_request':
      return <Globe className={`${cls} text-blue-400`} />;
    case 'email_action':
      return <Mail className={`${cls} text-blue-400`} />;
    case 'notification':
      return <Bell className={`${cls} text-blue-400`} />;
    case 'delay':
      return <Timer className={`${cls} text-slate-300`} />;
    case 'human_approval':
      return <ShieldAlert className={`${cls} text-amber-400`} />;
    case 'data_transformation':
      return <Sliders className={`${cls} text-cyan-400`} />;
    case 'end_workflow':
      return <Flag className={`${cls} text-rose-400`} />;
  }
}

function AuraFlowNodeCard({ data, selected }: NodeProps<Node<AuraNodeData>>) {
  const isTrigger = TRIGGER_SET.has(data.nodeType);
  const isEnd = data.nodeType === 'end_workflow';
  const isBranch = data.nodeType === 'conditional_branch';

  return (
    <div
      className={`min-w-[205px] rounded-xl border bg-slate-950/95 px-3.5 py-2.5 shadow-lg transition ${
        selected
          ? 'border-blue-400 ring-2 ring-blue-500/30'
          : isTrigger
            ? 'border-emerald-500/40'
            : data.nodeType === 'human_approval' || isBranch
              ? 'border-amber-500/40'
              : data.nodeType === 'ai_agent'
                ? 'border-violet-500/40'
                : 'border-slate-700'
      }`}
    >
      {!isTrigger && (
        <Handle type="target" position={Position.Left} className="!h-3 !w-3 !bg-blue-400" />
      )}

      <div className="flex items-center gap-2">
        <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-slate-900">
          {renderNodeIcon(data.nodeType)}
        </div>
        <div className="min-w-0 flex-1">
          <p className="truncate text-xs font-semibold text-white">{data.label}</p>
          <p className="truncate font-mono text-[10px] text-slate-400">{data.nodeType}</p>
        </div>
      </div>

      {isBranch ? (
        <div className="mt-2 flex items-center justify-between text-[10px] text-slate-400">
          <span className="text-emerald-300">true ↗</span>
          <span className="text-rose-300">false ↘</span>
          <Handle
            id="true"
            type="source"
            position={Position.Right}
            style={{ top: '32%' }}
            className="!h-3 !w-3 !bg-emerald-400"
          />
          <Handle
            id="false"
            type="source"
            position={Position.Right}
            style={{ top: '72%' }}
            className="!h-3 !w-3 !bg-rose-400"
          />
        </div>
      ) : !isEnd ? (
        <Handle type="source" position={Position.Right} className="!h-3 !w-3 !bg-violet-400" />
      ) : null}
    </div>
  );
}

const NODE_TYPES = { auraflow: AuraFlowNodeCard };

function dtoToFlowNodes(nodes: WorkflowNodeDto[]): Node<AuraNodeData>[] {
  return nodes.map((n) => ({
    id: n.id,
    type: 'auraflow',
    position: n.position ?? { x: 100, y: 120 },
    data: {
      nodeType: n.type,
      label: n.label,
      config: n.config ?? {},
    },
  }));
}

function dtoToFlowEdges(edges: WorkflowEdgeDto[]): Edge[] {
  return edges.map((e) => ({
    id: e.id,
    source: e.source,
    target: e.target,
    sourceHandle: e.source_handle ?? undefined,
    label: e.label ?? e.source_handle ?? undefined,
    animated: true,
    style: { stroke: e.source_handle === 'false' ? '#fb7185' : '#60a5fa' },
  }));
}

function AuraFlowStudioInner() {
  const { pushToast } = useAppState();
  const [tab, setTab] = useState<'canvas' | 'executions' | 'versions' | 'dlq'>('canvas');

  const [workflows, setWorkflows] = useState<WorkflowDto[]>([]);
  const [selectedWorkflowId, setSelectedWorkflowId] = useState<string>('');
  const [versions, setVersions] = useState<WorkflowVersionDto[]>([]);
  const [executions, setExecutions] = useState<ExecutionDto[]>([]);
  const [approvals, setApprovals] = useState<ApprovalDto[]>([]);
  const [deadLetters, setDeadLetters] = useState<DeadLetterDto[]>([]);
  const [quota, setQuota] = useState<QuotaDto | null>(null);

  const [nodes, setNodes, onNodesChange] = useNodesState<Node<AuraNodeData>>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([]);
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);

  const [triggerPayloadText, setTriggerPayloadText] = useState(
    '{"requester": "Ava Chen", "amount": 8500, "department": "Finance"}',
  );
  const [idempotencyKey, setIdempotencyKey] = useState('');
  const [runAsync, setRunAsync] = useState(false);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [running, setRunning] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);

  const activeWorkflow = useMemo(
    () => workflows.find((w) => w.id === selectedWorkflowId) ?? null,
    [workflows, selectedWorkflowId],
  );

  const selectedNode = useMemo(
    () => nodes.find((n) => n.id === selectedNodeId) ?? null,
    [nodes, selectedNodeId],
  );

  const loadStudioData = useCallback(
    async (keepSelectionId?: string) => {
      setLoading(true);
      setApiError(null);
      try {
        const [wfList, execList, aprList, dlqList, quotaInfo] = await Promise.all([
          apiRequest<WorkflowDto[]>('/api/v1/workflows'),
          apiRequest<ExecutionDto[]>('/api/v1/workflows/executions'),
          apiRequest<ApprovalDto[]>('/api/v1/workflows/approvals'),
          apiRequest<DeadLetterDto[]>('/api/v1/workflows/dead-letters'),
          apiRequest<QuotaDto>('/api/v1/workflows/quota'),
        ]);
        setWorkflows(wfList);
        setExecutions(execList);
        setApprovals(aprList);
        setDeadLetters(dlqList);
        setQuota(quotaInfo);

        const targetId = keepSelectionId || selectedWorkflowId || wfList[0]?.id || '';
        if (targetId) {
          const matched = wfList.find((w) => w.id === targetId) ?? wfList[0];
          if (matched) {
            setSelectedWorkflowId(matched.id);
            if (matched.active_version) {
              setNodes(dtoToFlowNodes(matched.active_version.nodes));
              setEdges(dtoToFlowEdges(matched.active_version.edges));
            }
            const verList = await apiRequest<WorkflowVersionDto[]>(
              `/api/v1/workflows/${matched.id}/versions`,
            );
            setVersions(verList);
          }
        }
      } catch (err) {
        setApiError(
          err instanceof ApiClientError
            ? `${err.code}: ${err.message}`
            : 'Backend API unreachable.',
        );
      } finally {
        setLoading(false);
      }
    },
    [selectedWorkflowId, setEdges, setNodes],
  );

  useEffect(() => {
    void loadStudioData();
  }, [loadStudioData]);

  const selectWorkflow = async (wf: WorkflowDto) => {
    setSelectedWorkflowId(wf.id);
    setSelectedNodeId(null);
    if (wf.active_version) {
      setNodes(dtoToFlowNodes(wf.active_version.nodes));
      setEdges(dtoToFlowEdges(wf.active_version.edges));
    }
    try {
      const verList = await apiRequest<WorkflowVersionDto[]>(`/api/v1/workflows/${wf.id}/versions`);
      setVersions(verList);
    } catch {
      setVersions([]);
    }
  };

  const isValidConnection = useCallback(
    (conn: Edge | Connection) => {
      if (!conn.source || !conn.target || conn.source === conn.target) return false;
      const src = nodes.find((n) => n.id === conn.source);
      const dst = nodes.find((n) => n.id === conn.target);
      if (!src || !dst) return false;
      if (TRIGGER_SET.has(dst.data.nodeType)) return false;
      if (src.data.nodeType === 'end_workflow') return false;
      return true;
    },
    [nodes],
  );

  const onConnect = useCallback(
    (params: Connection) => {
      if (!isValidConnection(params)) {
        pushToast('Invalid connection rejected by AURAFLOW rules', 'warning');
        return;
      }
      setEdges((eds) =>
        addEdge(
          {
            ...params,
            label: params.sourceHandle ?? undefined,
            animated: true,
            style: { stroke: params.sourceHandle === 'false' ? '#fb7185' : '#60a5fa' },
          },
          eds,
        ),
      );
    },
    [isValidConnection, pushToast, setEdges],
  );

  const addNodeToCanvas = (item: NodeCatalogItem, pos?: { x: number; y: number }) => {
    if (TRIGGER_SET.has(item.type) && nodes.some((n) => TRIGGER_SET.has(n.data.nodeType))) {
      pushToast('Workflow already has an entry trigger node', 'warning');
      return;
    }
    const id = `n_${Date.now().toString(36)}`;
    const position = pos ?? { x: 140 + (nodes.length % 5) * 90, y: 120 + (nodes.length % 4) * 70 };
    const newNode: Node<AuraNodeData> = {
      id,
      type: 'auraflow',
      position,
      data: {
        nodeType: item.type,
        label: item.label,
        config: structuredClone(item.defaultConfig),
      },
    };
    setNodes((prev) => [...prev, newNode]);
    setSelectedNodeId(id);
  };

  const handleSeedDemo = async () => {
    try {
      const created = await apiRequest<WorkflowDto>('/api/v1/workflows/seed-demo', {
        method: 'POST',
      });
      pushToast(`Seeded "${created.name}"`, 'success');
      await loadStudioData(created.id);
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Failed to seed demo workflow', 'danger');
    }
  };

  const handleSaveVersion = async () => {
    if (!activeWorkflow) return;
    setSaving(true);
    try {
      const payload = {
        nodes: nodes.map((n) => ({
          id: n.id,
          type: n.data.nodeType,
          label: n.data.label,
          position: { x: Math.round(n.position.x), y: Math.round(n.position.y) },
          config: n.data.config,
        })),
        edges: edges.map((e) => ({
          id: e.id,
          source: e.source,
          target: e.target,
          source_handle: e.sourceHandle ?? null,
          label: typeof e.label === 'string' ? e.label : null,
        })),
        settings: activeWorkflow.active_version?.settings ?? {
          max_attempts: 3,
          backoff_base_seconds: 0.05,
          timeout_seconds: 30,
        },
      };
      const updated = await apiRequest<WorkflowDto>(
        `/api/v1/workflows/${activeWorkflow.id}/versions`,
        {
          method: 'PUT',
          body: JSON.stringify(payload),
        },
      );
      pushToast(`Published v${updated.latest_version_number}`, 'success');
      await loadStudioData(updated.id);
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Validation or save failed', 'danger');
    } finally {
      setSaving(false);
    }
  };

  const handleToggleActive = async () => {
    if (!activeWorkflow) return;
    try {
      await apiRequest(
        `/api/v1/workflows/${activeWorkflow.id}/activation?is_active=${String(!activeWorkflow.is_active)}`,
        { method: 'PATCH' },
      );
      pushToast(activeWorkflow.is_active ? 'Workflow deactivated' : 'Workflow activated', 'info');
      await loadStudioData(activeWorkflow.id);
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Activation change failed', 'danger');
    }
  };

  const handleTriggerRun = async () => {
    if (!activeWorkflow) return;
    setRunning(true);
    try {
      const parsedPayload = JSON.parse(triggerPayloadText || '{}') as Record<string, unknown>;
      const exe = await apiRequest<ExecutionDto>(`/api/v1/workflows/${activeWorkflow.id}/trigger`, {
        method: 'POST',
        body: JSON.stringify({
          idempotency_key: idempotencyKey.trim() || null,
          payload: parsedPayload,
          run_async: runAsync,
        }),
      });
      pushToast(`Execution ${exe.status}: ${exe.id.slice(0, 8)}`, 'success');
      await loadStudioData(activeWorkflow.id);
      setTab('executions');
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Workflow execution failed', 'danger');
    } finally {
      setRunning(false);
    }
  };

  const handleSchedulerTick = async () => {
    try {
      const runs = await apiRequest<ExecutionDto[]>('/api/v1/workflows/scheduler/tick', {
        method: 'POST',
      });
      pushToast(`Scheduler triggered ${runs.length} scheduled workflow(s)`, 'success');
      await loadStudioData(activeWorkflow?.id);
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Scheduler tick failed', 'danger');
    }
  };

  const handleCancelExecution = async (executionId: string) => {
    try {
      await apiRequest(`/api/v1/workflows/executions/${executionId}/cancel`, {
        method: 'POST',
      });
      pushToast('Execution cancelled', 'info');
      await loadStudioData(activeWorkflow?.id);
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Cancel failed', 'danger');
    }
  };

  const handleDecideApproval = async (approvalId: string, decision: 'approved' | 'rejected') => {
    try {
      await apiRequest(`/api/v1/workflows/approvals/${approvalId}/decide`, {
        method: 'POST',
        body: JSON.stringify({ decision, note: `Decided in AURAFLOW Studio (${decision})` }),
      });
      pushToast(`Gate ${decision}`, 'success');
      await loadStudioData(activeWorkflow?.id);
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Approval decision failed', 'danger');
    }
  };

  const handleReplayDlq = async (dlqId: string) => {
    try {
      await apiRequest(`/api/v1/workflows/dead-letters/${dlqId}/replay`, { method: 'POST' });
      pushToast('Dead-letter execution replayed', 'success');
      await loadStudioData(activeWorkflow?.id);
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Replay failed', 'danger');
    }
  };

  const updateSelectedNode = (patch: Partial<AuraNodeData>) => {
    if (!selectedNodeId) return;
    setNodes((prev) =>
      prev.map((n) => (n.id === selectedNodeId ? { ...n, data: { ...n.data, ...patch } } : n)),
    );
  };

  const deleteSelectedNode = () => {
    if (!selectedNodeId) return;
    setNodes((prev) => prev.filter((n) => n.id !== selectedNodeId));
    setEdges((prev) =>
      prev.filter((e) => e.source !== selectedNodeId && e.target !== selectedNodeId),
    );
    setSelectedNodeId(null);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <StatusPill tone="violet">AURAFLOW · React Flow + Redis Execution Engine</StatusPill>
          <h1 className="mt-2 font-display text-2xl font-bold text-white">
            AURAFLOW Automation Studio
          </h1>
          <p className="text-sm text-slate-400">
            Visual DAG workflow designer with versioning, idempotency, retries, approvals, and
            dead-letter recovery.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="outline" onClick={() => void handleSeedDemo()}>
            <Sparkles className="h-4 w-4" /> Seed Demo Workflow
          </Button>
          <Button variant="outline" onClick={() => void handleSchedulerTick()}>
            <CalendarClock className="h-4 w-4" /> Scheduler Tick
          </Button>
          {activeWorkflow && (
            <>
              <Button variant="outline" onClick={() => void handleToggleActive()}>
                {activeWorkflow.is_active ? 'Deactivate' : 'Activate'}
              </Button>
              <Button variant="outline" onClick={() => void handleSaveVersion()} disabled={saving}>
                <Save className="h-4 w-4" /> {saving ? 'Saving...' : 'Save Version'}
              </Button>
              <Button onClick={() => void handleTriggerRun()} disabled={running}>
                <Play className="h-4 w-4" /> {running ? 'Running...' : 'Trigger Run'}
              </Button>
            </>
          )}
        </div>
      </div>

      <ApiConnectionBar
        error={apiError}
        onRefresh={() => void loadStudioData()}
        loading={loading}
      />

      {quota && (
        <div className="grid gap-4 sm:grid-cols-4">
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Workflows Used</CardDescription>
              <CardTitle className="text-xl text-white">
                {quota.workflows_count} / {quota.max_workflows}
              </CardTitle>
            </CardHeader>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Monthly Executions ({quota.period_ym})</CardDescription>
              <CardTitle className="text-xl text-blue-400">
                {quota.executions_used} / {quota.max_monthly_executions}
              </CardTitle>
            </CardHeader>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Pending Human Gates</CardDescription>
              <CardTitle className="text-xl text-amber-400">
                {approvals.filter((a) => a.status === 'pending').length}
              </CardTitle>
            </CardHeader>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Unresolved Dead Letters</CardDescription>
              <CardTitle className="text-xl text-rose-400">
                {deadLetters.filter((d) => !d.resolved).length}
              </CardTitle>
            </CardHeader>
          </Card>
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-900/50 p-3">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-medium text-slate-400">Active Workflow:</span>
          <Select
            aria-label="Select workflow"
            className="w-72"
            value={selectedWorkflowId}
            onChange={(e) => {
              const found = workflows.find((w) => w.id === e.target.value);
              if (found) void selectWorkflow(found);
            }}
          >
            <option value="">No workflows yet — click Seed Demo Workflow</option>
            {workflows.map((w) => (
              <option key={w.id} value={w.id}>
                {w.name} (v{w.latest_version_number} · {w.is_active ? 'Active' : 'Paused'})
              </option>
            ))}
          </Select>
          {activeWorkflow && (
            <Badge variant={activeWorkflow.is_active ? 'emerald' : 'secondary'}>
              {activeWorkflow.trigger_type} · v{activeWorkflow.latest_version_number}
            </Badge>
          )}
        </div>

        <div className="flex gap-1.5">
          {(
            [
              { id: 'canvas', label: 'Visual Canvas', icon: Workflow },
              { id: 'executions', label: 'Executions & Approvals', icon: History },
              { id: 'versions', label: 'Versions', icon: Layers },
              { id: 'dlq', label: 'Dead Letters', icon: RefreshCw },
            ] as const
          ).map((item) => {
            const Icon = item.icon;
            return (
              <Button
                key={item.id}
                size="sm"
                variant={tab === item.id ? 'default' : 'ghost'}
                onClick={() => setTab(item.id)}
              >
                <Icon className="h-3.5 w-3.5" /> {item.label}
              </Button>
            );
          })}
        </div>
      </div>

      {tab === 'canvas' && (
        <div className="grid gap-4 lg:grid-cols-12">
          <Card className="lg:col-span-3">
            <CardHeader className="pb-3">
              <CardTitle className="text-sm">13 Node Types</CardTitle>
              <CardDescription className="text-xs">
                Click or drag a node onto the AURAFLOW canvas.
              </CardDescription>
            </CardHeader>
            <CardContent className="max-h-[560px] space-y-2 overflow-y-auto">
              {NODE_CATALOG.map((item) => (
                <button
                  key={item.type}
                  type="button"
                  draggable
                  onDragStart={(e) =>
                    e.dataTransfer.setData('application/auraflow-node', item.type)
                  }
                  onClick={() => addNodeToCanvas(item)}
                  className="flex w-full items-center justify-between rounded-lg border border-slate-800 bg-slate-900/70 px-3 py-2 text-left text-xs text-slate-200 transition hover:border-blue-500/50 hover:bg-slate-900"
                >
                  <span className="flex items-center gap-2">
                    {renderNodeIcon(item.type)}
                    <span>{item.label}</span>
                  </span>
                  <Plus className="h-3.5 w-3.5 text-slate-500" />
                </button>
              ))}
            </CardContent>
          </Card>

          <Card className="lg:col-span-6 overflow-hidden">
            <div
              className="h-[600px] w-full bg-slate-950"
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                const typeName = e.dataTransfer.getData(
                  'application/auraflow-node',
                ) as AuraNodeType;
                const found = NODE_CATALOG.find((c) => c.type === typeName);
                if (found) addNodeToCanvas(found, { x: 260, y: 180 });
              }}
            >
              <ReactFlow
                nodes={nodes}
                edges={edges}
                nodeTypes={NODE_TYPES}
                onNodesChange={onNodesChange}
                onEdgesChange={onEdgesChange}
                onConnect={onConnect}
                isValidConnection={isValidConnection}
                onNodeClick={(_e, node) => setSelectedNodeId(node.id)}
                fitView
              >
                <Background color="#1e293b" gap={20} />
                <Controls />
                <MiniMap
                  nodeColor="#3b82f6"
                  maskColor="rgba(2, 6, 23, 0.75)"
                  style={{ backgroundColor: '#0f172a' }}
                />
              </ReactFlow>
            </div>
          </Card>

          <Card className="lg:col-span-3">
            <CardHeader className="pb-3">
              <CardTitle className="text-sm">Inspector &amp; Test Trigger</CardTitle>
              <CardDescription className="text-xs">
                {selectedNode
                  ? `Configuring ${selectedNode.data.nodeType}`
                  : 'Select a node or configure trigger payload'}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {selectedNode ? (
                <div className="space-y-3 border-b border-slate-800 pb-4">
                  <div className="space-y-1">
                    <label className="text-[11px] text-slate-400">Node Label</label>
                    <Input
                      value={selectedNode.data.label}
                      onChange={(e) => updateSelectedNode({ label: e.target.value })}
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="text-[11px] text-slate-400">Node Config (JSON)</label>
                    <Textarea
                      rows={6}
                      className="font-mono text-xs"
                      value={JSON.stringify(selectedNode.data.config, null, 2)}
                      onChange={(e) => {
                        try {
                          const parsed = JSON.parse(e.target.value) as Record<string, unknown>;
                          updateSelectedNode({ config: parsed });
                        } catch {
                          // wait until valid JSON is finished
                        }
                      }}
                    />
                  </div>
                  <Button
                    size="sm"
                    variant="outline"
                    className="w-full text-rose-300"
                    onClick={deleteSelectedNode}
                  >
                    <Trash2 className="h-3.5 w-3.5" /> Remove Node
                  </Button>
                </div>
              ) : null}

              <div className="space-y-2">
                <label className="text-xs font-medium text-slate-300">
                  Manual Trigger Input JSON
                </label>
                <Textarea
                  rows={4}
                  className="font-mono text-xs"
                  value={triggerPayloadText}
                  onChange={(e) => setTriggerPayloadText(e.target.value)}
                />
                <Input
                  placeholder="Optional idempotency key"
                  value={idempotencyKey}
                  onChange={(e) => setIdempotencyKey(e.target.value)}
                />
                <label className="flex items-center gap-2 text-xs text-slate-400">
                  <input
                    type="checkbox"
                    checked={runAsync}
                    onChange={(e) => setRunAsync(e.target.checked)}
                  />
                  Enqueue asynchronously to Redis ARQ worker
                </label>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {tab === 'executions' && (
        <div className="grid gap-6 lg:grid-cols-12">
          <Card className="lg:col-span-8">
            <CardHeader>
              <CardTitle>Execution History &amp; Step Logs</CardTitle>
              <CardDescription>
                Separated execution runtime with persisted state, retries, cancellation, and steps
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              {executions.length === 0 ? (
                <p className="text-sm text-slate-500">No executions yet.</p>
              ) : (
                executions.map((exe) => (
                  <div
                    key={exe.id}
                    className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <Badge
                          variant={
                            exe.status === 'completed'
                              ? 'emerald'
                              : exe.status === 'awaiting_approval'
                                ? 'amber'
                                : exe.status === 'cancelled' || exe.status === 'dead_letter'
                                  ? 'danger'
                                  : 'violet'
                          }
                        >
                          {exe.status}
                        </Badge>
                        <span className="font-mono text-slate-300">{exe.id.slice(0, 12)}</span>
                        <span className="text-slate-400">
                          trigger: {exe.trigger_type} · idemp: {exe.idempotency_key}
                        </span>
                      </div>
                      {(exe.status === 'queued' ||
                        exe.status === 'running' ||
                        exe.status === 'awaiting_approval') && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => void handleCancelExecution(exe.id)}
                        >
                          <StopCircle className="h-3.5 w-3.5" /> Cancel
                        </Button>
                      )}
                    </div>
                    {exe.error_message && <p className="mt-2 text-rose-300">{exe.error_message}</p>}
                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {exe.step_logs.map((st) => (
                        <Badge
                          key={st.id}
                          variant={
                            st.status === 'completed'
                              ? 'emerald'
                              : st.status === 'awaiting_approval'
                                ? 'amber'
                                : 'danger'
                          }
                        >
                          {st.node_label}: {st.status} ({st.duration_ms}ms)
                        </Badge>
                      ))}
                    </div>
                  </div>
                ))
              )}
            </CardContent>
          </Card>

          <Card className="lg:col-span-4">
            <CardHeader>
              <CardTitle>Human Approval Gates</CardTitle>
              <CardDescription>Resume or cancel paused workflow executions</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              {approvals.length === 0 ? (
                <p className="text-sm text-slate-500">No workflow approval gates.</p>
              ) : (
                approvals.map((apr) => (
                  <div
                    key={apr.id}
                    className="rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-xs"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-white">{apr.title}</span>
                      <Badge variant={apr.status === 'pending' ? 'amber' : 'emerald'}>
                        {apr.status}
                      </Badge>
                    </div>
                    <p className="mt-1 text-slate-400">Requires: {apr.required_permission}</p>
                    {apr.status === 'pending' && (
                      <div className="mt-2 flex gap-2">
                        <Button
                          size="sm"
                          onClick={() => void handleDecideApproval(apr.id, 'approved')}
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => void handleDecideApproval(apr.id, 'rejected')}
                        >
                          <XCircle className="h-3.5 w-3.5" /> Reject
                        </Button>
                      </div>
                    )}
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>
      )}

      {tab === 'versions' && (
        <Card>
          <CardHeader>
            <CardTitle>Immutable Workflow Versions</CardTitle>
            <CardDescription>Every save creates a versioned DAG snapshot</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            {versions.map((ver) => (
              <div
                key={ver.id}
                className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-900/60 px-4 py-3 text-xs"
              >
                <div>
                  <span className="font-semibold text-white">Version v{ver.version_number}</span>
                  <span className="ml-3 text-slate-400">
                    {ver.nodes.length} nodes · {ver.edges.length} edges
                  </span>
                </div>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => {
                    setNodes(dtoToFlowNodes(ver.nodes));
                    setEdges(dtoToFlowEdges(ver.edges));
                    setTab('canvas');
                  }}
                >
                  Load into Canvas
                </Button>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {tab === 'dlq' && (
        <Card>
          <CardHeader>
            <CardTitle>Dead-Letter Queue (DLQ)</CardTitle>
            <CardDescription>
              Failed executions after retry/backoff exhaustion ready for manual replay
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {deadLetters.length === 0 ? (
              <p className="text-sm text-slate-500">Zero dead-letter records.</p>
            ) : (
              deadLetters.map((dlq) => (
                <div
                  key={dlq.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-xs"
                >
                  <div>
                    <Badge variant={dlq.resolved ? 'emerald' : 'danger'}>
                      {dlq.resolved ? 'Replayed' : 'Unresolved'}
                    </Badge>
                    <p className="mt-1 text-slate-200">{dlq.failure_reason}</p>
                    <p className="text-slate-400">
                      Node: {dlq.last_node_id ?? 'unknown'} · Attempts: {dlq.attempts}
                    </p>
                  </div>
                  {!dlq.resolved && (
                    <Button size="sm" onClick={() => void handleReplayDlq(dlq.id)}>
                      <RefreshCw className="h-3.5 w-3.5" /> Replay
                    </Button>
                  )}
                </div>
              ))
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

export function AuraFlowStudio() {
  return (
    <ReactFlowProvider>
      <AuraFlowStudioInner />
    </ReactFlowProvider>
  );
}
