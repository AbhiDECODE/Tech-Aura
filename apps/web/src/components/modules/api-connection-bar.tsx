'use client';

import { KeyRound, RefreshCw, ShieldAlert, ShieldCheck } from 'lucide-react';
import { useState } from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { useAppState } from '@/context/app-state-context';
import { getStoredApiCredentials, setStoredApiCredentials } from '@/lib/api-client';

interface ApiConnectionBarProps {
  error: string | null;
  onRefresh: () => void;
  loading?: boolean;
}

export function ApiConnectionBar({ error, onRefresh, loading = false }: ApiConnectionBarProps) {
  const { refreshWorkspace, orgContext } = useAppState();
  const initial = getStoredApiCredentials();
  const [expanded, setExpanded] = useState(false);
  const [token, setToken] = useState(initial.token);
  const [orgId, setOrgId] = useState(initial.organizationId);

  const hasToken = Boolean(initial.token || token || orgContext);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setStoredApiCredentials(token, orgId);
    setExpanded(false);
    await refreshWorkspace();
    onRefresh();
  };

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800/90 bg-slate-950/60 px-4 py-2.5 text-xs">
        <div className="flex min-w-0 flex-wrap items-center gap-2.5">
          {error ? (
            <ShieldAlert className="h-4 w-4 text-amber-400" />
          ) : (
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
          )}
          <span className="text-slate-300">
            {error
              ? error
              : orgContext
                ? `Connected to FastAPI /api/v1 (${orgContext.organization_slug} · ${orgContext.role_slug}).`
                : hasToken
                  ? 'Bearer token set. Refreshing workspace context...'
                  : 'No API JWT configured in browser session. Sign in at /login or set Bearer JWT.'}
          </span>
          <Badge variant={error ? 'amber' : hasToken ? 'emerald' : 'secondary'}>
            {error ? 'API Attention' : hasToken ? 'JWT Ready' : 'Auth Required'}
          </Badge>
        </div>

        <div className="flex items-center gap-2">
          <Button size="sm" variant="outline" onClick={() => setExpanded((v) => !v)}>
            <KeyRound className="h-3.5 w-3.5" /> API Session
          </Button>
          <Button size="sm" variant="ghost" onClick={onRefresh} disabled={loading}>
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} /> Refresh
          </Button>
        </div>
      </div>

      {expanded && (
        <form
          onSubmit={save}
          className="grid gap-3 rounded-xl border border-blue-500/30 bg-slate-900/80 p-4 sm:grid-cols-12"
        >
          <div className="space-y-1 sm:col-span-6">
            <label htmlFor="apiJwt" className="text-[11px] font-medium text-slate-300">
              Supabase / API Bearer JWT
            </label>
            <Input
              id="apiJwt"
              type="password"
              value={token}
              onChange={(e) => setToken(e.target.value)}
              placeholder="eyJhbGciOi..."
            />
          </div>
          <div className="space-y-1 sm:col-span-4">
            <label htmlFor="apiOrg" className="text-[11px] font-medium text-slate-300">
              X-Organization-Id (optional)
            </label>
            <Input
              id="apiOrg"
              value={orgId}
              onChange={(e) => setOrgId(e.target.value)}
              placeholder="UUID of target organization"
            />
          </div>
          <div className="flex items-end gap-2 sm:col-span-2">
            <Button type="submit" size="sm" className="w-full">
              Apply
            </Button>
          </div>
        </form>
      )}
    </div>
  );
}
