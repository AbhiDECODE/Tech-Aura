'use client';

import { StatusPill } from '@techaura/ui';
import {
  BookOpen,
  CheckCircle2,
  Cpu,
  Play,
  Search,
  ShieldCheck,
  Terminal,
  XCircle,
} from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { ApiConnectionBar } from '@/components/modules/api-connection-bar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input, Select, Textarea } from '@/components/ui/input';
import { useAppState } from '@/context/app-state-context';
import { ApiClientError, apiRequest } from '@/lib/api-client';

interface AgentConfigItem {
  id: string;
  agent_key: string;
  display_name: string;
  provider: string;
  model: string;
  allowed_tools: string[];
  is_enabled: boolean;
}

interface KnowledgeBaseItem {
  id: string;
  name: string;
  slug: string;
  department_scope: string;
}

interface SearchHitItem {
  chunk_id: string;
  source_title: string;
  similarity: number;
  injection_flagged: boolean;
  excerpt: string;
}

interface ApprovalItem {
  id: string;
  agent_key: string;
  tool_name: string;
  required_permission: string;
  action_summary: string;
  status: string;
  created_at: string;
}

interface OrchestrateResult {
  execution_id: string;
  conversation_id: string;
  intent: string;
  selected_agent_key: string;
  provider: string;
  model: string;
  status: string;
  response_text: string;
  plan: { steps?: string[] };
  rag_citations: { chunk_id: string; source_title: string; similarity: number }[];
  tool_executions: {
    id: string;
    tool_name: string;
    status: string;
    required_permission: string;
    error_message: string | null;
  }[];
  pending_approvals: ApprovalItem[];
  total_tokens: number;
  estimated_cost_usd: number;
  latency_ms: number;
  attempts: number;
  error_code: string | null;
}

export default function AiCommandCentrePage() {
  const { orgContext, pushToast } = useAppState();
  const [agents, setAgents] = useState<AgentConfigItem[]>([]);
  const [knowledgeBases, setKnowledgeBases] = useState<KnowledgeBaseItem[]>([]);
  const [approvals, setApprovals] = useState<ApprovalItem[]>([]);

  const [selectedAgent, setSelectedAgent] = useState<string>('auto');
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [prompt, setPrompt] = useState('');
  const [traces, setTraces] = useState<OrchestrateResult[]>([]);

  // RAG knowledge management state
  const [kbName, setKbName] = useState('');
  const [kbSlug, setKbSlug] = useState('');
  const [docKbId, setDocKbId] = useState('');
  const [docTitle, setDocTitle] = useState('');
  const [docContent, setDocContent] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [searchHits, setSearchHits] = useState<SearchHitItem[]>([]);

  const [apiError, setApiError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setApiError(null);
    try {
      const [agentRows, kbRows, approvalRows] = await Promise.all([
        apiRequest<AgentConfigItem[]>('/api/v1/ai-platform/agents'),
        apiRequest<KnowledgeBaseItem[]>('/api/v1/ai-platform/knowledge-bases'),
        apiRequest<ApprovalItem[]>('/api/v1/ai-platform/approvals'),
      ]);
      setAgents(agentRows);
      setKnowledgeBases(kbRows);
      setApprovals(approvalRows);
      if (kbRows.length > 0 && !docKbId) {
        setDocKbId(kbRows[0]!.id);
      }
    } catch (err) {
      setApiError(
        err instanceof ApiClientError ? `${err.code}: ${err.message}` : 'Backend API unreachable.',
      );
    } finally {
      setLoading(false);
    }
  }, [docKbId]);

  useEffect(() => {
    void loadWorkspace();
  }, [loadWorkspace]);

  const executePrompt = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    if (prompt.trim().length < 2) {
      setFormError('Enter an instruction of at least 2 characters.');
      return;
    }

    setRunning(true);
    try {
      const res = await apiRequest<OrchestrateResult>('/api/v1/ai-platform/orchestrate', {
        method: 'POST',
        body: JSON.stringify({
          prompt: prompt.trim(),
          conversation_id: conversationId,
          agent_key: selectedAgent === 'auto' ? null : selectedAgent,
          include_rag: true,
        }),
      });
      setConversationId(res.conversation_id);
      setTraces((prev) => [res, ...prev]);
      setPrompt('');
      if (res.pending_approvals.length > 0) {
        await loadWorkspace();
      }
      pushToast(`Orchestrated by ${res.selected_agent_key}`, 'success');
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Orchestration failed');
    } finally {
      setRunning(false);
    }
  };

  const handleCreateKb = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!kbName.trim() || !kbSlug.trim()) return;
    try {
      const created = await apiRequest<KnowledgeBaseItem>('/api/v1/ai-platform/knowledge-bases', {
        method: 'POST',
        body: JSON.stringify({
          name: kbName.trim(),
          slug: kbSlug.trim().toLowerCase(),
          department_scope: 'company',
          description: 'Tenant RAG document repository',
        }),
      });
      setKbName('');
      setKbSlug('');
      setDocKbId(created.id);
      await loadWorkspace();
      pushToast('Knowledge base created', 'success');
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Failed to create KB', 'danger');
    }
  };

  const handleIngestDoc = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!docKbId || !docTitle.trim() || docContent.trim().length < 10) return;
    try {
      await apiRequest(`/api/v1/ai-platform/knowledge-bases/${docKbId}/documents`, {
        method: 'POST',
        body: JSON.stringify({
          source_title: docTitle.trim(),
          source_type: 'policy',
          content: docContent.trim(),
        }),
      });
      setDocTitle('');
      setDocContent('');
      pushToast('Document indexed into vector store', 'success');
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Document ingestion failed', 'danger');
    }
  };

  const handleVectorSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim().length < 2) return;
    try {
      const hits = await apiRequest<SearchHitItem[]>('/api/v1/ai-platform/knowledge-bases/search', {
        method: 'POST',
        body: JSON.stringify({ query: searchQuery.trim(), top_k: 4 }),
      });
      setSearchHits(hits);
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Vector search failed', 'danger');
    }
  };

  const handleApprovalDecision = async (approvalId: string, decision: 'approved' | 'rejected') => {
    try {
      await apiRequest(`/api/v1/ai-platform/approvals/${approvalId}/decide`, {
        method: 'POST',
        body: JSON.stringify({ decision, note: `Decided from AI Command Centre (${decision})` }),
      });
      await loadWorkspace();
      pushToast(`AI action ${decision}`, 'success');
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Approval update failed', 'danger');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <StatusPill tone="violet">Multi-Agent Orchestration &amp; RAG Platform</StatusPill>
          <h1 className="mt-2 font-display text-2xl font-bold text-white">AI Command Centre</h1>
          <p className="text-sm text-slate-400">
            11-step RBAC orchestrator for {orgContext?.organization_slug ?? 'active workspace'} via{' '}
            <code className="text-blue-300">POST /api/v1/ai-platform/orchestrate</code>.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="outline">{agents.length} agents configured</Badge>
          {conversationId && (
            <Button variant="ghost" size="sm" onClick={() => setConversationId(null)}>
              New Session
            </Button>
          )}
        </div>
      </div>

      <ApiConnectionBar error={apiError} onRefresh={() => void loadWorkspace()} loading={loading} />

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Cpu className="h-4 w-4 text-blue-400" /> Aura Orchestrator
            </CardTitle>
            <CardDescription>
              Auto-routes by intent or invokes a specific domain agent with RBAC and RAG.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={executePrompt} className="space-y-4">
              <div className="space-y-1.5">
                <label htmlFor="targetAgent" className="text-xs font-medium text-slate-300">
                  Agent Routing Mode
                </label>
                <Select
                  id="targetAgent"
                  value={selectedAgent}
                  onChange={(e) => setSelectedAgent(e.target.value)}
                >
                  <option value="auto">Auto-detect Intent (Aura Orchestrator)</option>
                  {agents.map((a) => (
                    <option key={a.agent_key} value={a.agent_key}>
                      {a.display_name} ({a.provider}/{a.model})
                    </option>
                  ))}
                </Select>
              </div>

              <div className="space-y-1.5">
                <label htmlFor="commandPrompt" className="text-xs font-medium text-slate-300">
                  Executive / Operational Instruction
                </label>
                <Textarea
                  id="commandPrompt"
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  placeholder="Analyze CRM pipeline, pending vendor expenses, or SLA support risks..."
                  rows={5}
                />
              </div>

              {formError && (
                <p role="alert" className="text-xs text-rose-300">
                  {formError}
                </p>
              )}

              <Button type="submit" className="w-full" disabled={running}>
                <Play className="h-4 w-4" /> {running ? 'Orchestrating...' : 'Run Orchestration'}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card className="lg:col-span-7">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Terminal className="h-4 w-4 text-emerald-400" /> Live Orchestration Traces
            </CardTitle>
            <CardDescription>
              Selected agent, verified tool execution records, RAG citations, and token costs
            </CardDescription>
          </CardHeader>
          <CardContent>
            {traces.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-800 p-8 text-center text-sm text-slate-500">
                Dispatch an instruction to inspect the 11-step orchestration trace.
              </div>
            ) : (
              <div className="space-y-3">
                {traces.map((tr) => (
                  <div
                    key={tr.execution_id}
                    className="rounded-xl border border-slate-800 bg-slate-900/60 p-4"
                  >
                    <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-xs">
                      <div className="flex items-center gap-2">
                        <Badge variant="violet">{tr.selected_agent_key}</Badge>
                        <Badge
                          variant={
                            tr.status === 'completed'
                              ? 'emerald'
                              : tr.status === 'awaiting_approval'
                                ? 'amber'
                                : 'danger'
                          }
                        >
                          {tr.status}
                        </Badge>
                        <span className="font-mono text-slate-400">
                          {tr.provider}/{tr.model}
                        </span>
                      </div>
                      <span className="text-slate-400">
                        {tr.total_tokens} tok · ${tr.estimated_cost_usd.toFixed(5)} ·{' '}
                        {tr.latency_ms}
                        ms
                      </span>
                    </div>

                    <p className="whitespace-pre-wrap text-sm text-slate-100">{tr.response_text}</p>

                    {tr.tool_executions.length > 0 && (
                      <div className="mt-3 flex flex-wrap gap-1.5">
                        {tr.tool_executions.map((tex) => (
                          <Badge
                            key={tex.id}
                            variant={
                              tex.status === 'executed'
                                ? 'emerald'
                                : tex.status === 'pending_approval'
                                  ? 'amber'
                                  : 'danger'
                            }
                          >
                            {tex.tool_name}: {tex.status}
                          </Badge>
                        ))}
                      </div>
                    )}

                    {tr.rag_citations.length > 0 && (
                      <p className="mt-2 text-xs text-blue-300">
                        RAG Sources:{' '}
                        {tr.rag_citations
                          .map((c) => `${c.source_title} (${c.similarity})`)
                          .join(', ')}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <BookOpen className="h-4 w-4 text-violet-400" /> RAG Knowledge Bases &amp; Vector
              Search
            </CardTitle>
            <CardDescription>
              Ingest policies/SOPs into tenant-isolated vector chunks with prompt-injection tagging
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={handleCreateKb} className="grid gap-2 sm:grid-cols-3">
              <Input
                placeholder="KB Name (e.g. Ops SOPs)"
                value={kbName}
                onChange={(e) => setKbName(e.target.value)}
              />
              <Input
                placeholder="slug (ops-sops)"
                value={kbSlug}
                onChange={(e) => setKbSlug(e.target.value)}
              />
              <Button type="submit" variant="outline">
                Create KB
              </Button>
            </form>

            <form onSubmit={handleIngestDoc} className="space-y-2 border-t border-slate-800 pt-4">
              <div className="grid gap-2 sm:grid-cols-2">
                <Select value={docKbId} onChange={(e) => setDocKbId(e.target.value)}>
                  <option value="">Select knowledge base</option>
                  {knowledgeBases.map((kb) => (
                    <option key={kb.id} value={kb.id}>
                      {kb.name} ({kb.slug})
                    </option>
                  ))}
                </Select>
                <Input
                  placeholder="Document Title"
                  value={docTitle}
                  onChange={(e) => setDocTitle(e.target.value)}
                />
              </div>
              <Textarea
                rows={3}
                placeholder="Paste trusted SOP, policy, or handbook text to chunk and embed..."
                value={docContent}
                onChange={(e) => setDocContent(e.target.value)}
              />
              <Button type="submit" size="sm" disabled={!docKbId}>
                Index Document into Vector Store
              </Button>
            </form>

            <form
              onSubmit={handleVectorSearch}
              className="flex gap-2 border-t border-slate-800 pt-4"
            >
              <Input
                placeholder="Semantic vector search query..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
              <Button type="submit" variant="outline">
                <Search className="h-4 w-4" /> Search
              </Button>
            </form>

            {searchHits.length > 0 && (
              <div className="space-y-2">
                {searchHits.map((hit) => (
                  <div
                    key={hit.chunk_id}
                    className="rounded-lg border border-slate-800 bg-slate-900/50 p-3 text-xs"
                  >
                    <div className="flex items-center justify-between text-slate-300">
                      <span className="font-semibold">{hit.source_title}</span>
                      <Badge variant={hit.injection_flagged ? 'danger' : 'emerald'}>
                        sim {hit.similarity}
                      </Badge>
                    </div>
                    <p className="mt-1 text-slate-400">{hit.excerpt}</p>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-amber-400" /> AI Action Approval Gate
            </CardTitle>
            <CardDescription>
              Write actions proposed by agents wait here for explicit human permission approval
            </CardDescription>
          </CardHeader>
          <CardContent>
            {approvals.length === 0 ? (
              <p className="text-sm text-slate-500">No pending or recent AI approval requests.</p>
            ) : (
              <div className="space-y-3">
                {approvals.slice(0, 6).map((apr) => (
                  <div
                    key={apr.id}
                    className="rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-xs"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <Badge variant="violet">{apr.tool_name}</Badge>
                      <Badge
                        variant={
                          apr.status === 'executed'
                            ? 'emerald'
                            : apr.status === 'pending'
                              ? 'amber'
                              : 'danger'
                        }
                      >
                        {apr.status}
                      </Badge>
                    </div>
                    <p className="mt-1.5 text-slate-200">{apr.action_summary}</p>
                    <p className="mt-0.5 text-[11px] text-slate-400">
                      Requires: {apr.required_permission}
                    </p>
                    {apr.status === 'pending' && (
                      <div className="mt-2 flex gap-2">
                        <Button
                          size="sm"
                          onClick={() => void handleApprovalDecision(apr.id, 'approved')}
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" /> Approve &amp; Execute
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => void handleApprovalDecision(apr.id, 'rejected')}
                        >
                          <XCircle className="h-3.5 w-3.5" /> Reject
                        </Button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
