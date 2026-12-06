'use client';

import Link from 'next/link';
import { Send, ShieldAlert, Sparkles } from 'lucide-react';
import { useState } from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Drawer } from '@/components/ui/modal';
import { useAppState } from '@/context/app-state-context';
import { apiRequest } from '@/lib/api-client';

interface OrchestrateDrawerResponse {
  execution_id: string;
  conversation_id: string;
  intent: string;
  selected_agent_key: string;
  provider: string;
  model: string;
  status: string;
  response_text: string;
  total_tokens: number;
  estimated_cost_usd: number;
  latency_ms: number;
  rag_citations: { source_title: string }[];
  pending_approvals: { id: string; action_summary: string }[];
}

interface ChatTurn {
  id: string;
  role: 'user' | 'assistant' | 'error';
  text: string;
  agentKey?: string;
  meta?: string;
  pendingApprovalCount?: number;
}

const PRESET_PROMPTS = [
  'Summarize executive KPIs and department performance.',
  'Review finance cash flow, invoices, and pending expenses.',
  'Identify open customer support tickets at SLA risk.',
] as const;

export function AiCeoDrawer() {
  const { ceoDrawerOpen, setCeoDrawerOpen, activeOrg, orgContext } = useAppState();
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [turns, setTurns] = useState<ChatTurn[]>([
    {
      id: 'init',
      role: 'assistant',
      agentKey: 'aura_orchestrator',
      text: 'Connected to TECH AURA Multi-Agent Orchestrator (`POST /api/v1/ai-platform/orchestrate`). Ask any executive or operational question.',
    },
  ]);

  const sendPrompt = async (promptText: string) => {
    const clean = promptText.trim();
    if (!clean || sending) return;

    const userTurnId = `u_${Date.now()}`;
    setTurns((prev) => [...prev, { id: userTurnId, role: 'user', text: clean }]);
    setInput('');
    setSending(true);

    try {
      const contextualPrompt = activeOrg
        ? `[Org: ${activeOrg.name} | Role: ${orgContext?.role_slug ?? 'member'}] ${clean}`
        : clean;

      const res = await apiRequest<OrchestrateDrawerResponse>('/api/v1/ai-platform/orchestrate', {
        method: 'POST',
        body: JSON.stringify({
          prompt: contextualPrompt,
          conversation_id: conversationId,
          include_rag: true,
        }),
      });

      setConversationId(res.conversation_id);

      setTurns((prev) => [
        ...prev,
        {
          id: `a_${Date.now()}`,
          role: 'assistant',
          agentKey: res.selected_agent_key,
          text: res.response_text,
          pendingApprovalCount: res.pending_approvals.length,
          meta: `${res.selected_agent_key} · ${res.provider}/${res.model} · ${res.total_tokens} tok · $${res.estimated_cost_usd.toFixed(5)} · ${res.latency_ms}ms`,
        },
      ]);
    } catch (err) {
      setTurns((prev) => [
        ...prev,
        {
          id: `e_${Date.now()}`,
          role: 'error',
          text: err instanceof Error ? err.message : 'Orchestrator request failed.',
        },
      ]);
    } finally {
      setSending(false);
    }
  };

  return (
    <Drawer
      open={ceoDrawerOpen}
      onClose={() => setCeoDrawerOpen(false)}
      title="Aura Multi-Agent Assistant"
      subtitle={
        activeOrg ? `Organization: ${activeOrg.name}` : 'Authenticate to connect AI Platform'
      }
    >
      <div className="flex h-full flex-col gap-4">
        <div className="flex flex-wrap gap-1.5">
          {PRESET_PROMPTS.map((p) => (
            <button
              key={p}
              type="button"
              disabled={sending}
              onClick={() => void sendPrompt(p)}
              className="rounded-full border border-violet-500/30 bg-violet-500/10 px-2.5 py-1 text-left text-[11px] text-violet-200 transition hover:bg-violet-500/20 disabled:opacity-50"
            >
              {p}
            </button>
          ))}
        </div>

        <div className="flex-1 space-y-3 overflow-y-auto rounded-xl border border-slate-800/80 bg-slate-950/50 p-3">
          {turns.map((turn) => (
            <div
              key={turn.id}
              className={`rounded-lg p-3 text-xs leading-relaxed ${
                turn.role === 'user'
                  ? 'ml-6 border border-blue-500/30 bg-blue-600/20 text-blue-100'
                  : turn.role === 'error'
                    ? 'mr-4 border border-rose-500/40 bg-rose-950/40 text-rose-200'
                    : 'mr-4 border border-slate-800 bg-slate-900/90 text-slate-200'
              }`}
            >
              <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
                {turn.role === 'assistant' ? (
                  <span className="inline-flex items-center gap-1">
                    <Sparkles className="h-3 w-3 text-violet-400" />
                    <Badge variant="violet">{turn.agentKey ?? 'aura_orchestrator'}</Badge>
                  </span>
                ) : turn.role === 'error' ? (
                  <Badge variant="danger">Error</Badge>
                ) : (
                  <Badge variant="secondary">You</Badge>
                )}
                {turn.meta && <span className="text-[10px] text-slate-400">{turn.meta}</span>}
              </div>
              <p className="whitespace-pre-wrap">{turn.text}</p>
              {turn.pendingApprovalCount ? (
                <div className="mt-2 inline-flex items-center gap-1 rounded border border-amber-500/40 bg-amber-500/10 px-2 py-0.5 text-[11px] text-amber-200">
                  <ShieldAlert className="h-3 w-3" /> {turn.pendingApprovalCount} write action(s)
                  awaiting approval
                </div>
              ) : null}
            </div>
          ))}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            void sendPrompt(input);
          }}
          className="flex gap-2"
        >
          <Input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask executive question..."
            aria-label="Ask Aura Multi-Agent Assistant"
            disabled={sending}
          />
          <Button type="submit" size="icon" aria-label="Send prompt" disabled={sending}>
            <Send className="h-4 w-4" />
          </Button>
        </form>

        <Button asChild variant="outline" size="sm" onClick={() => setCeoDrawerOpen(false)}>
          <Link href="/dashboard/command-centre">Open Full AI Command Centre</Link>
        </Button>
      </div>
    </Drawer>
  );
}
