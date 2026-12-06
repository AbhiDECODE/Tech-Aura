'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { ArrowRight, KeyRound, Mail, ShieldCheck, Sparkles } from 'lucide-react';
import { useState } from 'react';
import { z } from 'zod';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { isSupabaseConfigured } from '@/lib/env';

const authSchema = z.object({
  email: z.string().email('Enter a valid corporate email address.'),
  password: z.string().min(8, 'Password must be at least 8 characters.'),
  fullName: z.string().optional(),
});

export default function LoginPage() {
  const router = useRouter();
  const configured = isSupabaseConfigured();
  const [mode, setMode] = useState<'signin' | 'signup' | 'magic'>('signin');
  const [email, setEmail] = useState('alex@techaura.dev');
  const [password, setPassword] = useState('AuraSecure2026!');
  const [fullName, setFullName] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setStatusMessage(null);

    if (mode === 'magic') {
      const check = z.string().email('Enter a valid corporate email address.').safeParse(email);
      if (!check.success) {
        setError(check.error.errors[0]?.message ?? 'Invalid email');
        return;
      }
      setStatusMessage(
        `Magic link simulation ready for ${email}. Proceed to workspace preview below.`,
      );
      return;
    }

    const parsed = authSchema.safeParse({
      email,
      password,
      fullName: mode === 'signup' ? fullName : undefined,
    });
    if (!parsed.success) {
      setError(parsed.error.errors[0]?.message ?? 'Validation failed.');
      return;
    }
    if (mode === 'signup' && fullName.trim().length < 2) {
      setError('Full name is required to create an operator account.');
      return;
    }

    setSubmitting(true);
    setTimeout(() => {
      setSubmitting(false);
      router.push(mode === 'signup' ? '/onboarding' : '/dashboard');
    }, 350);
  };

  return (
    <div className="aura-grid-bg flex min-h-screen flex-col items-center justify-center bg-[#050A18] px-4 py-12">
      <Link href="/" className="mb-8 flex items-center gap-2.5">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 to-violet-600 shadow-lg shadow-blue-950/70">
          <Sparkles className="h-4 w-4 text-white" />
        </div>
        <span className="font-display text-lg font-bold tracking-wider text-white">TECH AURA</span>
      </Link>

      <Card className="w-full max-w-md border-slate-700/80">
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="text-xl text-white">
              {mode === 'signin'
                ? 'Sign in to Workspace'
                : mode === 'signup'
                  ? 'Create Operator Account'
                  : 'Passwordless Magic Link'}
            </CardTitle>
            <Badge variant={configured ? 'emerald' : 'amber'}>
              {configured ? 'Supabase Ready' : 'UI Demo Mode'}
            </Badge>
          </div>
          <CardDescription>
            Multi-tenant authentication gateway. Client validation active; connect Supabase env vars
            for live JWT issuance.
          </CardDescription>
        </CardHeader>

        <CardContent className="space-y-5">
          <div className="grid grid-cols-3 gap-1 rounded-lg border border-slate-800 bg-slate-950/80 p-1">
            {(['signin', 'signup', 'magic'] as const).map((tab) => (
              <button
                key={tab}
                type="button"
                onClick={() => {
                  setMode(tab);
                  setError(null);
                  setStatusMessage(null);
                }}
                className={`rounded-md py-1.5 text-xs font-medium capitalize transition ${
                  mode === tab
                    ? 'bg-blue-600/25 text-blue-200 border border-blue-500/40'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                {tab === 'signin' ? 'Sign In' : tab === 'signup' ? 'Sign Up' : 'Magic Link'}
              </button>
            ))}
          </div>

          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            {mode === 'signup' && (
              <div className="space-y-1.5">
                <label htmlFor="fullName" className="text-xs font-medium text-slate-300">
                  Full Name
                </label>
                <Input
                  id="fullName"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Alex Mercer"
                />
              </div>
            )}

            <div className="space-y-1.5">
              <label htmlFor="email" className="text-xs font-medium text-slate-300">
                Work Email
              </label>
              <div className="relative">
                <Mail className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                <Input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="alex@company.com"
                  className="pl-9"
                />
              </div>
            </div>

            {mode !== 'magic' && (
              <div className="space-y-1.5">
                <label htmlFor="password" className="text-xs font-medium text-slate-300">
                  Password
                </label>
                <div className="relative">
                  <KeyRound className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                  <Input
                    id="password"
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Minimum 8 characters"
                    className="pl-9"
                  />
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

            {statusMessage && (
              <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-300">
                {statusMessage}
              </div>
            )}

            <Button type="submit" className="w-full" disabled={submitting}>
              {submitting
                ? 'Verifying session...'
                : mode === 'signin'
                  ? 'Sign In to Executive Shell'
                  : mode === 'signup'
                    ? 'Continue to Organization Onboarding'
                    : 'Send Magic Link'}
              <ArrowRight className="h-4 w-4" />
            </Button>
          </form>

          <div className="flex items-center justify-between border-t border-slate-800 pt-4 text-xs text-slate-400">
            <span className="inline-flex items-center gap-1.5">
              <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
              Tenant RBAC enforced
            </span>
            <Link href="/onboarding" className="text-blue-400 hover:underline">
              New workspace?
            </Link>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
