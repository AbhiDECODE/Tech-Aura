'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { ArrowRight, KeyRound, Mail, ShieldCheck, Sparkles } from 'lucide-react';
import { useState } from 'react';
import { z } from 'zod';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input, Textarea } from '@/components/ui/input';
import { useAppState } from '@/context/app-state-context';
import { apiRequest, setStoredApiCredentials } from '@/lib/api-client';
import { isSupabaseConfigured } from '@/lib/env';
import { createSupabaseBrowserClient } from '@/lib/supabase/client';

const authSchema = z.object({
  email: z.string().email('Enter a valid corporate email address.'),
  password: z.string().min(8, 'Password must be at least 8 characters.'),
});

export default function LoginPage() {
  const router = useRouter();
  const { refreshWorkspace, pushToast } = useAppState();
  const configured = isSupabaseConfigured();

  const [mode, setMode] = useState<'signin' | 'signup' | 'magic' | 'token'>(
    configured ? 'signin' : 'token',
  );
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [manualJwt, setManualJwt] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const syncAndRoute = async (accessToken: string, nameOverride?: string) => {
    setStoredApiCredentials(accessToken, '');
    await apiRequest('/api/v1/users/sync', {
      method: 'POST',
      token: accessToken,
      body: JSON.stringify({ full_name: nameOverride || undefined }),
    });
    const orgs = await apiRequest<{ organization: { id: string } }[]>('/api/v1/organizations', {
      token: accessToken,
    });
    if (orgs[0]) {
      setStoredApiCredentials(accessToken, orgs[0].organization.id);
    }
    await refreshWorkspace();
    pushToast('Authenticated with FastAPI & Supabase', 'success');
    router.push(orgs.length > 0 ? '/dashboard' : '/onboarding');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setStatusMessage(null);

    if (mode === 'token') {
      if (manualJwt.trim().length < 20) {
        setError('Paste a valid signed HS256 Bearer JWT.');
        return;
      }
      setSubmitting(true);
      try {
        await syncAndRoute(manualJwt.trim());
      } catch (err) {
        setError(err instanceof Error ? err.message : 'JWT verification failed.');
      } finally {
        setSubmitting(false);
      }
      return;
    }

    if (!configured) {
      setError(
        'Supabase environment variables are not configured. Use Bearer JWT mode or configure NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY.',
      );
      return;
    }

    const supabase = createSupabaseBrowserClient();

    if (mode === 'magic') {
      const check = z.string().email('Enter a valid corporate email address.').safeParse(email);
      if (!check.success) {
        setError(check.error.errors[0]?.message ?? 'Invalid email');
        return;
      }
      setSubmitting(true);
      try {
        const { error: otpError } = await supabase.auth.signInWithOtp({ email: email.trim() });
        if (otpError) throw otpError;
        setStatusMessage(`Magic link sent to ${email.trim()}. Check your inbox.`);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Magic link request failed.');
      } finally {
        setSubmitting(false);
      }
      return;
    }

    const parsed = authSchema.safeParse({ email, password });
    if (!parsed.success) {
      setError(parsed.error.errors[0]?.message ?? 'Validation failed.');
      return;
    }
    if (mode === 'signup' && fullName.trim().length < 2) {
      setError('Full name is required to create an operator account.');
      return;
    }

    setSubmitting(true);
    try {
      if (mode === 'signup') {
        const { data, error: signUpErr } = await supabase.auth.signUp({
          email: email.trim(),
          password,
          options: { data: { full_name: fullName.trim() } },
        });
        if (signUpErr) throw signUpErr;
        if (data.session?.access_token) {
          await syncAndRoute(data.session.access_token, fullName.trim());
        } else {
          setStatusMessage(
            'Account created. Verify your email address, then sign in to sync your workspace.',
          );
        }
      } else {
        const { data, error: signInErr } = await supabase.auth.signInWithPassword({
          email: email.trim(),
          password,
        });
        if (signInErr) throw signInErr;
        if (!data.session?.access_token) {
          throw new Error('No access token returned by Supabase.');
        }
        await syncAndRoute(data.session.access_token);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed.');
    } finally {
      setSubmitting(false);
    }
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
                  : mode === 'magic'
                    ? 'Passwordless Magic Link'
                    : 'Authenticate with Bearer JWT'}
            </CardTitle>
            <Badge variant={configured ? 'emerald' : 'amber'}>
              {configured ? 'Supabase Ready' : 'JWT Mode'}
            </Badge>
          </div>
          <CardDescription>
            Authenticates against Supabase Auth and provisions your user via{' '}
            <code className="text-blue-300">POST /api/v1/users/sync</code>.
          </CardDescription>
        </CardHeader>

        <CardContent className="space-y-5">
          <div className="grid grid-cols-4 gap-1 rounded-lg border border-slate-800 bg-slate-950/80 p-1">
            {(['signin', 'signup', 'magic', 'token'] as const).map((tab) => (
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
                {tab === 'signin'
                  ? 'Sign In'
                  : tab === 'signup'
                    ? 'Sign Up'
                    : tab === 'magic'
                      ? 'Magic'
                      : 'JWT'}
              </button>
            ))}
          </div>

          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            {mode === 'token' ? (
              <div className="space-y-1.5">
                <label htmlFor="manualJwt" className="text-xs font-medium text-slate-300">
                  Signed Supabase / HS256 JWT
                </label>
                <Textarea
                  id="manualJwt"
                  value={manualJwt}
                  onChange={(e) => setManualJwt(e.target.value)}
                  placeholder="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
                  rows={4}
                />
              </div>
            ) : (
              <>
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
              </>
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
                ? 'Verifying with backend...'
                : mode === 'signin'
                  ? 'Sign In'
                  : mode === 'signup'
                    ? 'Create Account'
                    : mode === 'magic'
                      ? 'Send Magic Link'
                      : 'Verify JWT & Sync User'}
              <ArrowRight className="h-4 w-4" />
            </Button>
          </form>

          <div className="flex items-center justify-between border-t border-slate-800 pt-4 text-xs text-slate-400">
            <span className="inline-flex items-center gap-1.5">
              <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
              Server-verified JWT &amp; RBAC
            </span>
            <Link href="/dashboard" className="text-blue-400 hover:underline">
              Open Dashboard
            </Link>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
