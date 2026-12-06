'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { ArrowLeft, ArrowRight, Building2, Check, Layers, Sparkles } from 'lucide-react';
import { useState } from 'react';
import { ApiConnectionBar } from '@/components/modules/api-connection-bar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input, Select } from '@/components/ui/input';
import { useAppState } from '@/context/app-state-context';
import { apiRequest, getStoredApiCredentials, setStoredApiCredentials } from '@/lib/api-client';

const STEPS = ['Organization Identity', 'Initial Departments', 'Confirm & Provision'] as const;

const DEPARTMENT_PRESETS = [
  { code: 'ENG', name: 'Engineering & Platform' },
  { code: 'FIN', name: 'Finance & Treasury' },
  { code: 'HR', name: 'People & HR' },
  { code: 'REV', name: 'Revenue & CRM' },
  { code: 'MKT', name: 'Growth & Marketing' },
  { code: 'OPS', name: 'Operations & Support' },
] as const;

export default function OnboardingPage() {
  const router = useRouter();
  const { refreshWorkspace, pushToast } = useAppState();
  const [step, setStep] = useState(0);
  const [orgName, setOrgName] = useState('');
  const [slug, setSlug] = useState('');
  const [plan, setPlan] = useState<'enterprise' | 'growth' | 'starter'>('growth');
  const [region, setRegion] = useState<'us-east' | 'eu-central' | 'ap-south'>('us-east');
  const [selectedDepts, setSelectedDepts] = useState<string[]>(['ENG', 'FIN', 'HR', 'OPS']);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const toggleDept = (code: string) => {
    setSelectedDepts((prev) =>
      prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code],
    );
  };

  const nextStep = () => {
    setError(null);
    if (step === 0) {
      if (orgName.trim().length < 2) {
        setError('Organization name must be at least 2 characters.');
        return;
      }
      if (!/^[a-z0-9][a-z0-9-]*[a-z0-9]$/.test(slug.trim())) {
        setError('Slug must use lowercase letters, digits, or hyphens (min 2 chars).');
        return;
      }
    }
    setStep((s) => Math.min(STEPS.length - 1, s + 1));
  };

  const finishOnboarding = async () => {
    setError(null);
    setSubmitting(true);
    try {
      const created = await apiRequest<{ id: string; name: string }>('/api/v1/organizations', {
        method: 'POST',
        body: JSON.stringify({
          name: orgName.trim(),
          slug: slug.trim(),
          plan,
          region,
        }),
      });

      const creds = getStoredApiCredentials();
      setStoredApiCredentials(creds.token, created.id);

      for (const code of selectedDepts) {
        const preset = DEPARTMENT_PRESETS.find((d) => d.code === code);
        if (!preset) continue;
        await apiRequest('/api/v1/departments', {
          method: 'POST',
          organizationId: created.id,
          body: JSON.stringify({ code: preset.code, name: preset.name }),
        });
      }

      await refreshWorkspace();
      pushToast(`Organization "${created.name}" created in PostgreSQL`, 'success');
      router.push('/dashboard');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Provisioning failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="aura-grid-bg min-h-screen bg-[#050A18] px-4 py-10 text-slate-100">
      <div className="mx-auto max-w-3xl space-y-6">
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
            <Link href="/dashboard">Back to Dashboard</Link>
          </Button>
        </div>

        <ApiConnectionBar error={error} onRefresh={() => void refreshWorkspace()} />

        <div className="grid grid-cols-3 gap-2">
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
              <Badge variant="violet">POST /api/v1/organizations</Badge>
            </div>
            <CardDescription>
              Creates organization, seeds 8 RBAC roles, assigns you as Owner, and registers initial
              departments in PostgreSQL.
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
                    Plan Tier
                  </label>
                  <Select
                    id="orgPlan"
                    value={plan}
                    onChange={(e) => setPlan(e.target.value as 'enterprise' | 'growth' | 'starter')}
                  >
                    <option value="starter">Starter</option>
                    <option value="growth">Growth</option>
                    <option value="enterprise">Enterprise</option>
                  </Select>
                </div>
                <div className="space-y-1.5 sm:col-span-2">
                  <label htmlFor="orgRegion" className="text-xs font-medium text-slate-300">
                    Data Residency Region
                  </label>
                  <Select
                    id="orgRegion"
                    value={region}
                    onChange={(e) =>
                      setRegion(e.target.value as 'us-east' | 'eu-central' | 'ap-south')
                    }
                  >
                    <option value="us-east">US-East</option>
                    <option value="eu-central">EU-Central</option>
                    <option value="ap-south">AP-South</option>
                  </Select>
                </div>
              </div>
            )}

            {step === 1 && (
              <div className="grid gap-2.5 sm:grid-cols-2">
                {DEPARTMENT_PRESETS.map((dept) => {
                  const selected = selectedDepts.includes(dept.code);
                  return (
                    <button
                      key={dept.code}
                      type="button"
                      onClick={() => toggleDept(dept.code)}
                      className={`flex items-start justify-between rounded-xl border p-3 text-left transition ${
                        selected
                          ? 'border-blue-500/50 bg-blue-600/15 text-white'
                          : 'border-slate-800 bg-slate-900/50 text-slate-400 hover:border-slate-700'
                      }`}
                    >
                      <div>
                        <div className="text-sm font-medium">{dept.name}</div>
                        <div className="text-[11px] text-slate-400">Code: {dept.code}</div>
                      </div>
                      <div
                        className={`flex h-5 w-5 items-center justify-center rounded border ${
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
              <div className="space-y-3 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-4 text-xs text-emerald-200">
                <div className="flex items-center gap-2 font-semibold">
                  <Building2 className="h-4 w-4" />
                  Organization: {orgName} ({slug})
                </div>
                <div className="flex items-center gap-2 text-emerald-300/90">
                  <Layers className="h-4 w-4" />
                  Plan: {plan} · Region: {region} · Departments:{' '}
                  {selectedDepts.join(', ') || 'None'}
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
                disabled={step === 0 || submitting}
              >
                <ArrowLeft className="h-4 w-4" /> Back
              </Button>

              {step < STEPS.length - 1 ? (
                <Button onClick={nextStep}>
                  Continue <ArrowRight className="h-4 w-4" />
                </Button>
              ) : (
                <Button
                  variant="emerald"
                  onClick={() => void finishOnboarding()}
                  disabled={submitting}
                >
                  {submitting ? 'Provisioning...' : 'Provision Organization'}{' '}
                  <Check className="h-4 w-4" />
                </Button>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
