'use client';

import Link from 'next/link';
import { Send, Sparkles } from 'lucide-react';
import { useState } from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Drawer } from '@/components/ui/modal';
import { useAppState } from '@/context/app-state-context';

interface ChatTurn {
  id: string;
  role: 'user' | 'assistant';
  text: string;
}

const PRESET_PROMPTS = [
  'Summarize cash runway and burn rate',
  'Which approvals need immediate action?',
  'Where is revenue pipeline concentrated?',
] as const;

export function AiCeoDrawer() {
  const { ceoDrawerOpen, setCeoDrawerOpen, activeOrg, pendingApprovalsCount, deals } =
    useAppState();
  const [input, setInput] = useState('');
  const [turns, setTurns] = useState<ChatTurn[]>([
    {
      id: 'init',
      role: 'assistant',
      text: `Executive telemetry loaded for ${activeOrg.name}. Ask for cashflow briefs, department bottlenecks, or approval impact.`,
    },
  ]);

  const sendPrompt = (promptText: string) => {
    const clean = promptText.trim();
    if (!clean) return;
    const totalPipeline = deals.reduce((sum, d) => sum + d.value, 0);
    const reply = clean.toLowerCase().includes('approval')
      ? `${activeOrg.name} has ${pendingApprovalsCount} pending approvals. Prioritizing the AWS reserved compute commitment saves ~$4.1k/mo.`
      : clean.toLowerCase().includes('pipeline') || clean.toLowerCase().includes('revenue')
        ? `${activeOrg.name} is at $${activeOrg.mrrK}k MRR with $${(totalPipeline / 1000).toFixed(0)}k active CRM deal value across ${deals.length} tracked deals.`
        : `[Simulated AI CEO Brief — ${activeOrg.name}] MRR is $${activeOrg.mrrK}k against $${activeOrg.burnK}k monthly burn (${activeOrg.runwayMonths} months runway). AI agents saved $${activeOrg.aiSavingsK}k this cycle.`;

    setTurns((prev) => [
      ...prev,
      { id: `u_${Date.now()}`, role: 'user', text: clean },
      { id: `a_${Date.now() + 1}`, role: 'assistant', text: reply },
    ]);
    setInput('');
  };

  return (
    <Drawer
      open={ceoDrawerOpen}
      onClose={() => setCeoDrawerOpen(false)}
      title="AI CEO Assistant"
      subtitle={`Context: ${activeOrg.name} (Frontend simulation mode)`}
    >
      <div className="flex h-full flex-col gap-4">
        <div className="flex flex-wrap gap-1.5">
          {PRESET_PROMPTS.map((p) => (
            <button
              key={p}
              type="button"
              onClick={() => sendPrompt(p)}
              className="rounded-full border border-violet-500/30 bg-violet-500/10 px-2.5 py-1 text-left text-[11px] text-violet-200 transition hover:bg-violet-500/20"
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
                  ? 'ml-6 bg-blue-600/20 text-blue-100 border border-blue-500/30'
                  : 'mr-4 bg-slate-900/90 text-slate-200 border border-slate-800'
              }`}
            >
              <div className="mb-1 flex items-center gap-1.5">
                {turn.role === 'assistant' ? (
                  <>
                    <Sparkles className="h-3 w-3 text-violet-400" />
                    <Badge variant="violet">AI CEO</Badge>
                  </>
                ) : (
                  <Badge variant="secondary">You</Badge>
                )}
              </div>
              {turn.text}
            </div>
          ))}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendPrompt(input);
          }}
          className="flex gap-2"
        >
          <Input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask executive question..."
            aria-label="Ask AI CEO Assistant"
          />
          <Button type="submit" size="icon" aria-label="Send prompt">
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
