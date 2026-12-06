'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { BUSINESS_MODULES } from '@techaura/config';
import { ArrowLeft, ArrowRight, Building2, Check, Cpu, Sparkles, Users } from 'lucide-react';
import { useState } from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input, Select } from '@/components/ui/input';
import { useAppState } from '@/context/app-state-context';

const STEPS = [
  'Organization Profile',
  'Active OS Modules',
  'AI Governance',
  'Invite Operators',
] as const;

export default function OnboardingPage() {
  const router = useRouter();
  const { addOrganization } = useAppState();
  const [step, setStep] = useState(0);
  const [orgName, setOrgName] = useState('');
  const [slug, setSlug] = useState('');
  const [plan, setPlan] = useState<'Enterprise' | 'Growth' | 'Starter'>('Growth');
  const [region, setRegion] = useState('US-East');
  const [selectedModules, setSelectedModules] = useState<string[]>([
    'dashboard',
    'command-centre',
    'finance',
    'hr',
    'crm',
    'approvals',
  ]);
  const [aiProvider, setAiProvider] = useState('mock');
  const [requireHumanApproval, setRequireHumanApproval] = useState(true);
  const [inviteEmails, setInviteEmails] = useState('cfo@company.com, ops@company.com');
  const [error, setError] = useState<string | null>(null);

  const toggleModule = (id: string) => {
    setSelectedModules((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id],
    );
  };

  const nextStep = () => {
    setError(null);
    if (step === 0) {
      if (orgName.trim().length < 2) {
        setError('Organization name must be at least 2 characters.');
        return;
      }
      if (!/^[a-z0-9-]{2,}$/.test(slug.trim())) {
        setError('Workspace slug must use lowercase letters, numbers, or hyphens.');
        return;
      }
    }
    if (step === 1 && selectedModules.length === 0) {
      setError('Select at least one OS module to initialize.');
      return;
    }
    setStep((s) => Math.min(STEPS.length - 1, s + 1));
  };

  const finishOnboarding = () => {
    addOrganization({
      name: orgName.trim(),
      slug: slug.trim(),
      plan,
      region,
      mrrK: plan === 'Enterprise' ? 350 : plan === 'Growth' ? 140 : 45,
      burnK: plan === 'Enterprise' ? 160 : plan === 'Growth' ? 80 : 28,
      runwayMonths: 24,
      headcount: 32,
      pipelineK: 620,
      aiSavingsK: 18,
    });
    router.push('/dashboard');
  };

  return (
    <div className="aura-grid-bg min-h-screen bg-[#050A18] px-4 py-10 text-slate-100">
      <div className="mx-auto max-w-3xl space-y-8">
        <div className="flex items-center justify-between">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-blue-500 to-violet-600">
              <Sparkles className="h-4 w-4 text-white" />
            </div>
            <span className="font-display text-base font-bold tracking-wider text-white">
              TECH AURA
            </span>
          </Link>
          <Button asChild variant="ghost" size="sm">
            <Link href="/dashboard">Skip to Dashboard</Link>
          </Button>
        </div>

        {/* Stepper */}
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          {STEPS.map((label, idx) => (
            <div
              key={label}
              className={`rounded-xl border px-3 py-2.5 text-xs transition ${
                idx === step
                  ? 'border-blue-500/50 bg-blue-600/20 text-white'
                  : idx < step
                    ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-200'
                    : 'border-slate-800 bg-slate-900/50 text-slate-500'
              }`}
            >
              <div className="font-semibold">Step {idx + 1}</div>
              <div className="mt-0.5 truncate">{label}</div>
            </div>
          ))}
        </div>

        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="text-xl text-white">{STEPS[step]}</CardTitle>
              <Badge variant="violet">Provisioning Wizard</Badge>
            </div>
            <CardDescription>
              Configure tenant isolation, enabled business modules, and AI safety policies.
            </CardDescription>
          </CardHeader>

          <CardContent className="space-y-6">
            {step === 0 && (
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-1.5 sm:col-span-2">
                  <label htmlFor="orgName" className="text-xs font-medium text-slate-300">
                    Organization Name
                  </label>
                  <Input
                    id="orgName"
                    value={orgName}
                    onChange={(e) => {
                      const val = e.target.value;
                      setOrgName(val);
                      setSlug(
                        val
                          .toLowerCase()
                          .replace(/[^a-z0-9]+/g, '-')
                          .replace(/^-|-$/g, ''),
                      );
                    }}
                    placeholder="Hyperion Robotics Inc."
                  />
                </div>
                <div className="space-y-1.5">
                  <label htmlFor="orgSlug" className="text-xs font-medium text-slate-300">
                    Tenant Slug
                  </label>
                  <Input
                    id="orgSlug"
                    value={slug}
                    onChange={(e) => setSlug(e.target.value)}
                    placeholder="hyperion-robotics"
                  />
                </div>
                <div className="space-y-1.5">
                  <label htmlFor="orgPlan" className="text-xs font-medium text-slate-300">
                    Subscription Tier
                  </label>
                  <Select
                    id="orgPlan"
                    value={plan}
                    onChange={(e) => setPlan(e.target.value as 'Enterprise' | 'Growth' | 'Starter')}
                  >
                    <option value="Starter">Starter</option>
                    <option value="Growth">Growth</option>
                    <option value="Enterprise">Enterprise</option>
                  </Select>
                </div>
                <div className="space-y-1.5 sm:col-span-2">
                  <label htmlFor="orgRegion" className="text-xs font-medium text-slate-300">
                    Primary Data Residency Region
                  </label>
                  <Select id="orgRegion" value={region} onChange={(e) => setRegion(e.target.value)}>
                    <option value="US-East">US-East (Virginia)</option>
                    <option value="EU-Central">EU-Central (Frankfurt)</option>
                    <option value="AP-South">AP-South (Mumbai / Singapore)</option>
                  </Select>
                </div>
              </div>
            )}

            {step === 1 && (
              <div className="grid gap-2.5 sm:grid-cols-2">
                {BUSINESS_MODULES.map((mod) => {
                  const selected = selectedModules.includes(mod.id);
                  return (
                    <button
                      key={mod.id}
                      type="button"
                      onClick={() => toggleModule(mod.id)}
                      className={`flex items-start justify-between rounded-xl border p-3 text-left transition ${
                        selected
                          ? 'border-blue-500/50 bg-blue-600/15 text-white'
                          : 'border-slate-800 bg-slate-900/50 text-slate-400 hover:border-slate-700'
                      }`}
                    >
                      <div className="pr-2">
                        <div className="text-sm font-medium">{mod.name}</div>
                        <div className="mt-0.5 text-[11px] text-slate-400">{mod.summary}</div>
                      </div>
                      <div
                        className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded border ${
                          selected
                            ? 'border-blue-400 bg-blue-500 text-white'
                            : 'border-slate-700 bg-slate-950'
                        }`}
                      >
                        {selected && <Check className="h-3.5 w-3.5" />}
                      </div>
                    </button>
                  );
                })}
              </div>
            )}

            {step === 2 && (
              <div className="space-y-4">
                <div className="space-y-1.5">
                  <label htmlFor="aiProvider" className="text-xs font-medium text-slate-300">
                    Default AI Model Provider
                  </label>
                  <Select
                    id="aiProvider"
                    value={aiProvider}
                    onChange={(e) => setAiProvider(e.target.value)}
                  >
                    <option value="mock">Mock Deterministic Engine (Local Dev)</option>
                    <option value="openai">OpenAI (GPT-4o / o-series)</option>
                    <option value="anthropic">Anthropic (Claude Sonnet)</option>
                    <option value="gemini">Google Gemini (2.5 Flash / Pro)</option>
                  </Select>
                </div>

                <label className="flex cursor-pointer items-start gap-3 rounded-xl border border-slate-800 bg-slate-900/60 p-4">
                  <input
                    type="checkbox"
                    checked={requireHumanApproval}
                    onChange={(e) => setRequireHumanApproval(e.target.checked)}
                    className="mt-1 h-4 w-4 accent-blue-500"
                  />
                  <div>
                    <div className="flex items-center gap-2 text-sm font-medium text-white">
                      <Cpu className="h-4 w-4 text-violet-400" />
                      Require Human-in-the-Loop Approval for Financial &amp; HR Mutations
                    </div>
                    <p className="mt-1 text-xs text-slate-400">
                      Routes AI-proposed spend above $5,000 or headcount offers to the Approvals
                      queue.
                    </p>
                  </div>
                </label>
              </div>
            )}

            {step === 3 && (
              <div className="space-y-4">
                <div className="space-y-1.5">
                  <label htmlFor="invites" className="text-xs font-medium text-slate-300">
                    Initial Executive &amp; Department Invites (comma-separated)
                  </label>
                  <Input
                    id="invites"
                    value={inviteEmails}
                    onChange={(e) => setInviteEmails(e.target.value)}
                  />
                </div>
                <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-4 text-xs text-emerald-200">
                  <div className="flex items-center gap-2 font-semibold">
                    <Building2 className="h-4 w-4" />
                    Ready to launch {orgName || 'new workspace'} ({plan} · {region})
                  </div>
                  <p className="mt-1 text-emerald-300/80">
                    <Users className="mr-1 inline h-3.5 w-3.5" />
                    {selectedModules.length} modules enabled · AI provider: {aiProvider}
                  </p>
                </div>
              </div>
            )}

            {error && (
              <div
                role="alert"
                className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-300"
              >
                {error}
              </div>
            )}

            <div className="flex items-center justify-between border-t border-slate-800 pt-4">
              <Button
                variant="outline"
                onClick={() => {
                  setError(null);
                  setStep((s) => Math.max(0, s - 1));
                }}
                disabled={step === 0}
              >
                <ArrowLeft className="h-4 w-4" /> Back
              </Button>

              {step < STEPS.length - 1 ? (
                <Button onClick={nextStep}>
                  Continue <ArrowRight className="h-4 w-4" />
                </Button>
              ) : (
                <Button variant="emerald" onClick={finishOnboarding}>
                  Provision &amp; Open Dashboard <Check className="h-4 w-4" />
                </Button>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
