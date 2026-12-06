'use client';

import { AIProviderRegistry } from '@techaura/ai-sdk';
import type { AIProviderId } from '@techaura/types';
import { StatusPill } from '@techaura/ui';
import { Cpu, Play, Terminal } from 'lucide-react';
import { useMemo, useState } from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Select, Textarea } from '@/components/ui/input';
import { useAppState } from '@/context/app-state-context';

interface ExecutionTrace {
  id: string;
  provider: string;
  model: string;
  prompt: string;
  output: string;
  tokens: number;
  latencyMs: number;
}

export default function AiCommandCentrePage() {
  const { activeOrg, pushToast } = useAppState();
  const registry = useMemo(() => new AIProviderRegistry('mock'), []);
  const [provider, setProvider] = useState<AIProviderId>('mock');
  const [prompt, setPrompt] = useState(
    'Analyze Q4 burn trajectory and propose 2 cost-optimization actions.',
  );
  const [error, setError] = useState<string | null>(null);
  const [running, setRunning] = useState(false);
  const [traces, setTraces] = useState<ExecutionTrace[]>([]);

  const executePrompt = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (prompt.trim().length < 5) {
      setError('Enter a prompt of at least 5 characters.');
      return;
    }

    setRunning(true);
    try {
      // Simulated client execution through @techaura/ai-sdk; falls back to mock adapter when external keys are backend-only.
      const res = await registry.complete({
        tenantId: activeOrg.id,
        provider: 'mock',
        messages: [{ role: 'user', content: prompt.trim() }],
      });
      setTraces((prev) => [
        {
          id: `tr_${Date.now()}`,
          provider: `${provider} (simulated via mock SDK)`,
          model: res.model,
          prompt: prompt.trim(),
          output: res.content,
          tokens: res.usage.totalTokens,
          latencyMs: res.latencyMs,
        },
        ...prev,
      ]);
      pushToast('Command executed in AI Command Centre', 'success');
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <StatusPill tone="violet">Model-Agnostic AI Gateway</StatusPill>
          <h1 className="mt-2 font-display text-2xl font-bold text-white">AI Command Centre</h1>
          <p className="text-sm text-slate-400">
            Execute cross-module prompts for {activeOrg.name} with normalized token telemetry.
          </p>
        </div>
        <Badge variant="outline">SDK: @techaura/ai-sdk</Badge>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Cpu className="h-4 w-4 text-blue-400" /> Prompt Orchestrator
            </CardTitle>
            <CardDescription>
              Select routing provider. Live external keys execute server-side in FastAPI; browser
              preview runs deterministic mock SDK.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={executePrompt} className="space-y-4">
              <div className="space-y-1.5">
                <label htmlFor="provider" className="text-xs font-medium text-slate-300">
                  Target Model Provider
                </label>
                <Select
                  id="provider"
                  value={provider}
                  onChange={(e) => setProvider(e.target.value as AIProviderId)}
                >
                  <option value="mock">Mock Local Engine (techaura-mock-v1)</option>
                  <option value="openai">OpenAI (GPT-4o-mini)</option>
                  <option value="anthropic">Anthropic (Claude 3.5 Sonnet)</option>
                  <option value="gemini">Google Gemini (2.5 Flash)</option>
                </Select>
              </div>

              <div className="space-y-1.5">
                <label htmlFor="commandPrompt" className="text-xs font-medium text-slate-300">
                  Executive Instruction
                </label>
                <Textarea
                  id="commandPrompt"
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  rows={5}
                />
              </div>

              {error && (
                <p role="alert" className="text-xs text-rose-300">
                  {error}
                </p>
              )}

              <Button type="submit" className="w-full" disabled={running}>
                <Play className="h-4 w-4" /> {running ? 'Running...' : 'Dispatch Prompt'}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card className="lg:col-span-7">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Terminal className="h-4 w-4 text-emerald-400" /> Execution Trace Log
            </CardTitle>
            <CardDescription>Tenant-isolated completions and token accounting</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {traces.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-800 p-8 text-center text-xs text-slate-400">
                Dispatch a prompt to inspect normalized provider response and token telemetry.
              </div>
            ) : (
              traces.map((trace) => (
                <div
                  key={trace.id}
                  className="space-y-2 rounded-xl border border-slate-800 bg-slate-950/60 p-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                    <Badge variant="violet">{trace.provider}</Badge>
                    <span className="text-slate-400">
                      {trace.tokens} tokens · {trace.latencyMs}ms
                    </span>
                  </div>
                  <p className="text-xs text-slate-400">Prompt: {trace.prompt}</p>
                  <p className="rounded-lg bg-slate-900/90 p-3 font-mono text-xs text-emerald-300">
                    {trace.output}
                  </p>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
