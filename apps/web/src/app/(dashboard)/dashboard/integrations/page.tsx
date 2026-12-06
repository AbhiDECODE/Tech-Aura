'use client';

import {
  Activity,
  CheckCircle2,
  KeyRound,
  Plug,
  RefreshCw,
  Search,
  ShieldCheck,
  Trash2,
  Webhook,
  Zap,
} from 'lucide-react';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { ApiConnectionBar } from '@/components/modules/api-connection-bar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input, Textarea } from '@/components/ui/input';
import { Modal } from '@/components/ui/modal';
import { useAppState } from '@/context/app-state-context';
import { ApiClientError, apiRequest } from '@/lib/api-client';

interface CatalogItem {
  provider_key: string;
  display_name: string;
  category: string;
  auth_mode: string;
  description: string;
  default_scopes: string[];
  required_config_fields: string[];
  supported_actions: string[];
}

interface ConnectionItem {
  id: string;
  provider_key: string;
  display_name: string;
  auth_mode: string;
  status: string;
  scopes: string[];
  config: Record<string, unknown>;
  has_credentials: boolean;
  credential_hint: string;
  external_account_id: string | null;
  last_error: string | null;
  calls_count: number;
  webhook_events_count: number;
}

interface UsageSummary {
  total_connections: number;
  connected_count: number;
  error_or_expired_count: number;
  revoked_count: number;
  total_api_calls: number;
  total_webhook_events: number;
  recent_failures: number;
}

interface LogItem {
  id: string;
  provider_key: string;
  operation: string;
  status: string;
  http_status: number | null;
  attempts: number;
  duration_ms: number;
  error_message: string | null;
  created_at: string;
}

interface WebhookEventItem {
  id: string;
  provider_key: string;
  delivery_id: string;
  event_type: string;
  signature_verified: boolean;
  status: string;
  created_at: string;
}

export default function IntegrationsPage() {
  const { pushToast } = useAppState();
  const [catalog, setCatalog] = useState<CatalogItem[]>([]);
  const [connections, setConnections] = useState<ConnectionItem[]>([]);
  const [usage, setUsage] = useState<UsageSummary | null>(null);
  const [logs, setLogs] = useState<LogItem[]>([]);
  const [webhookEvents, setWebhookEvents] = useState<WebhookEventItem[]>([]);

  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');
  const [tab, setTab] = useState<'hub' | 'logs' | 'webhooks'>('hub');
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);

  const [configuringProvider, setConfiguringProvider] = useState<CatalogItem | null>(null);
  const [displayName, setDisplayName] = useState('');
  const [configText, setConfigText] = useState('{}');
  const [secretInputText, setSecretInputText] = useState('{}');
  const [formError, setFormError] = useState<string | null>(null);

  const [actionConn, setActionConn] = useState<ConnectionItem | null>(null);
  const [actionName, setActionName] = useState('');
  const [actionParamsText, setActionParamsText] = useState('{}');
  const [actionResult, setActionResult] = useState<string | null>(null);

  const loadHubData = useCallback(async () => {
    setLoading(true);
    setApiError(null);
    try {
      const [cat, conns, usg, lg, wh] = await Promise.all([
        apiRequest<CatalogItem[]>('/api/v1/integrations/catalog'),
        apiRequest<ConnectionItem[]>('/api/v1/integrations/connections'),
        apiRequest<UsageSummary>('/api/v1/integrations/usage'),
        apiRequest<LogItem[]>('/api/v1/integrations/logs'),
        apiRequest<WebhookEventItem[]>('/api/v1/integrations/webhooks/events'),
      ]);
      setCatalog(cat);
      setConnections(conns);
      setUsage(usg);
      setLogs(lg);
      setWebhookEvents(wh);
    } catch (err) {
      setApiError(
        err instanceof ApiClientError ? `${err.code}: ${err.message}` : 'Backend API unreachable.',
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadHubData();
  }, [loadHubData]);

  const categories = useMemo(
    () => ['All', ...Array.from(new Set(catalog.map((c) => c.category)))],
    [catalog],
  );

  const visibleCatalog = useMemo(
    () =>
      catalog.filter((item) => {
        if (category !== 'All' && item.category !== category) return false;
        if (!search.trim()) return true;
        const q = search.toLowerCase();
        return (
          item.display_name.toLowerCase().includes(q) ||
          item.description.toLowerCase().includes(q) ||
          item.provider_key.toLowerCase().includes(q)
        );
      }),
    [catalog, category, search],
  );

  const openConfigure = (provider: CatalogItem) => {
    setConfiguringProvider(provider);
    setDisplayName(provider.display_name);
    const cfgSeed: Record<string, string> = {};
    for (const field of provider.required_config_fields) {
      cfgSeed[field] = '';
    }
    setConfigText(JSON.stringify(cfgSeed, null, 2));
    if (provider.auth_mode === 'oauth2') {
      setSecretInputText('{}');
    } else if (provider.provider_key === 'razorpay') {
      setSecretInputText('{"key_id": "", "key_secret": "", "webhook_secret": ""}');
    } else if (provider.provider_key === 'webhooks') {
      setSecretInputText('{"webhook_secret": ""}');
    } else if (provider.provider_key === 'whatsapp_business') {
      setSecretInputText('{"access_token": "", "app_secret": ""}');
    } else {
      setSecretInputText('{"api_key": ""}');
    }
    setFormError(null);
  };

  const handleSaveConnection = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!configuringProvider) return;
    setFormError(null);
    try {
      const config = JSON.parse(configText || '{}') as Record<string, unknown>;
      const credentials = JSON.parse(secretInputText || '{}') as Record<string, unknown>;
      const created = await apiRequest<ConnectionItem>('/api/v1/integrations/connections', {
        method: 'POST',
        body: JSON.stringify({
          provider_key: configuringProvider.provider_key,
          display_name: displayName.trim() || configuringProvider.display_name,
          scopes: configuringProvider.default_scopes,
          config,
          credentials,
        }),
      });
      setSecretInputText('{}');
      setConfiguringProvider(null);
      await loadHubData();
      pushToast(
        created.status === 'connected'
          ? `${created.display_name} verified and connected`
          : `${created.display_name} saved (${created.status})`,
        created.status === 'connected' ? 'success' : 'info',
      );
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Failed to configure connection');
    }
  };

  const handleStartOAuth = async (connId: string) => {
    try {
      const redirectUri =
        typeof window !== 'undefined'
          ? `${window.location.origin}/dashboard/integrations`
          : 'http://localhost:3000/dashboard/integrations';
      const res = await apiRequest<{ authorize_url: string }>(
        `/api/v1/integrations/connections/${connId}/oauth/authorize`,
        {
          method: 'POST',
          body: JSON.stringify({ redirect_uri: redirectUri }),
        },
      );
      window.open(res.authorize_url, '_blank', 'noopener,noreferrer');
      pushToast('OAuth consent window opened', 'info');
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'OAuth init failed', 'danger');
    }
  };

  const handleVerify = async (connId: string) => {
    try {
      const res = await apiRequest<ConnectionItem>(
        `/api/v1/integrations/connections/${connId}/verify`,
        { method: 'POST' },
      );
      await loadHubData();
      pushToast(
        res.status === 'connected'
          ? `Live verification succeeded (${res.external_account_id ?? 'verified'})`
          : `Verification failed: ${res.last_error ?? res.status}`,
        res.status === 'connected' ? 'success' : 'danger',
      );
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Verification failed', 'danger');
    }
  };

  const handleRefreshToken = async (connId: string) => {
    try {
      await apiRequest(`/api/v1/integrations/connections/${connId}/refresh`, { method: 'POST' });
      await loadHubData();
      pushToast('OAuth access token refreshed and verified', 'success');
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Token refresh failed', 'danger');
    }
  };

  const handleRevoke = async (connId: string) => {
    try {
      await apiRequest(`/api/v1/integrations/connections/${connId}/revoke`, { method: 'POST' });
      await loadHubData();
      pushToast('Connection revoked and credentials scrubbed', 'info');
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Revocation failed', 'danger');
    }
  };

  const handleRunAction = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!actionConn) return;
    setActionResult(null);
    try {
      const params = JSON.parse(actionParamsText || '{}') as Record<string, unknown>;
      const res = await apiRequest<{ http_status: number | null; attempts: number; data: unknown }>(
        `/api/v1/integrations/connections/${actionConn.id}/execute`,
        {
          method: 'POST',
          body: JSON.stringify({ action: actionName.trim(), params }),
        },
      );
      setActionResult(JSON.stringify(res, null, 2));
      await loadHubData();
      pushToast(`Action ${actionName} executed`, 'success');
    } catch (err) {
      setActionResult(err instanceof Error ? err.message : 'Execution failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">TECH AURA Integration Hub</h1>
          <p className="text-sm text-slate-400">
            Encrypted server-side credential vault, OAuth2 lifecycle, live verification, and signed
            webhook routing across 10 enterprise connectors.
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant={tab === 'hub' ? 'default' : 'outline'} onClick={() => setTab('hub')}>
            <Plug className="h-4 w-4" /> Connectors
          </Button>
          <Button variant={tab === 'logs' ? 'default' : 'outline'} onClick={() => setTab('logs')}>
            <Activity className="h-4 w-4" /> Logs ({logs.length})
          </Button>
          <Button
            variant={tab === 'webhooks' ? 'default' : 'outline'}
            onClick={() => setTab('webhooks')}
          >
            <Webhook className="h-4 w-4" /> Webhooks ({webhookEvents.length})
          </Button>
        </div>
      </div>

      <ApiConnectionBar error={apiError} onRefresh={() => void loadHubData()} loading={loading} />

      {usage && (
        <div className="grid gap-4 sm:grid-cols-4">
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Verified Connected</CardDescription>
              <CardTitle className="text-2xl text-emerald-400">
                {usage.connected_count} / {usage.total_connections}
              </CardTitle>
            </CardHeader>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>API Calls Executed</CardDescription>
              <CardTitle className="text-2xl text-blue-400">{usage.total_api_calls}</CardTitle>
            </CardHeader>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Verified Webhook Events</CardDescription>
              <CardTitle className="text-2xl text-violet-400">
                {usage.total_webhook_events}
              </CardTitle>
            </CardHeader>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Failures / Expired</CardDescription>
              <CardTitle className="text-2xl text-amber-400">
                {usage.recent_failures} ({usage.error_or_expired_count})
              </CardTitle>
            </CardHeader>
          </Card>
        </div>
      )}

      {tab === 'hub' && (
        <>
          {connections.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4 text-emerald-400" /> Active Organization
                  Connections
                </CardTitle>
                <CardDescription>
                  Tokens are Fernet-encrypted at rest and never returned to the browser.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {connections.map((conn) => {
                  const meta = catalog.find((c) => c.provider_key === conn.provider_key);
                  return (
                    <div
                      key={conn.id}
                      className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-xs"
                    >
                      <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-sm font-semibold text-white">
                            {conn.display_name}
                          </span>
                          <Badge
                            variant={
                              conn.status === 'connected'
                                ? 'emerald'
                                : conn.status === 'revoked'
                                  ? 'danger'
                                  : 'amber'
                            }
                          >
                            {conn.status}
                          </Badge>
                          <Badge variant="outline">{conn.auth_mode}</Badge>
                          {conn.credential_hint && (
                            <span className="font-mono text-slate-400">
                              vault {conn.credential_hint}
                            </span>
                          )}
                        </div>
                        <p className="text-slate-400">
                          Account: {conn.external_account_id ?? 'unverified'} · Calls:{' '}
                          {conn.calls_count} · Webhooks: {conn.webhook_events_count}
                        </p>
                        {conn.last_error && <p className="text-rose-300">{conn.last_error}</p>}
                      </div>
                      <div className="flex flex-wrap gap-2">
                        {conn.auth_mode === 'oauth2' && conn.status !== 'revoked' && (
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => void handleStartOAuth(conn.id)}
                          >
                            <KeyRound className="h-3.5 w-3.5" /> Authorize OAuth
                          </Button>
                        )}
                        {conn.status !== 'revoked' && (
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => void handleVerify(conn.id)}
                          >
                            <CheckCircle2 className="h-3.5 w-3.5" /> Verify Live
                          </Button>
                        )}
                        {conn.auth_mode === 'oauth2' && conn.has_credentials && (
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => void handleRefreshToken(conn.id)}
                          >
                            <RefreshCw className="h-3.5 w-3.5" /> Refresh
                          </Button>
                        )}
                        {conn.status === 'connected' && (
                          <Button
                            size="sm"
                            onClick={() => {
                              setActionConn(conn);
                              setActionName(meta?.supported_actions[0] ?? '');
                              setActionParamsText('{}');
                              setActionResult(null);
                            }}
                          >
                            <Zap className="h-3.5 w-3.5" /> Execute
                          </Button>
                        )}
                        {conn.status !== 'revoked' && (
                          <Button
                            size="sm"
                            variant="ghost"
                            className="text-rose-300"
                            onClick={() => void handleRevoke(conn.id)}
                          >
                            <Trash2 className="h-3.5 w-3.5" /> Revoke
                          </Button>
                        )}
                      </div>
                    </div>
                  );
                })}
              </CardContent>
            </Card>
          )}

          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="relative w-full sm:max-w-xs">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
              <Input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search connectors..."
                className="pl-9"
              />
            </div>
            <div className="flex flex-wrap gap-1.5">
              {categories.map((cat) => (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setCategory(cat)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                    category === cat
                      ? 'bg-blue-600/25 text-blue-300 border border-blue-500/40'
                      : 'bg-slate-900 text-slate-400 hover:text-slate-200 border border-slate-800'
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>
          </div>

          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {visibleCatalog.map((item) => (
              <Card key={item.provider_key} className="flex flex-col justify-between">
                <CardHeader>
                  <div className="flex items-center justify-between gap-2">
                    <CardTitle className="text-base">{item.display_name}</CardTitle>
                    <Badge variant="violet">{item.auth_mode}</Badge>
                  </div>
                  <CardDescription>{item.category}</CardDescription>
                </CardHeader>
                <CardContent className="space-y-3">
                  <p className="text-xs text-slate-300">{item.description}</p>
                  <p className="text-[11px] text-slate-400">
                    Scopes: {item.default_scopes.slice(0, 2).join(', ')}
                    {item.default_scopes.length > 2 ? '...' : ''}
                  </p>
                  <Button
                    size="sm"
                    variant="outline"
                    className="w-full"
                    onClick={() => openConfigure(item)}
                  >
                    Configure Connector
                  </Button>
                </CardContent>
              </Card>
            ))}
          </div>
        </>
      )}

      {tab === 'logs' && (
        <Card>
          <CardHeader>
            <CardTitle>Integration API &amp; Retry Logs</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {logs.map((lg) => (
              <div
                key={lg.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-800 bg-slate-900/60 px-4 py-2.5 text-xs"
              >
                <div className="flex items-center gap-2">
                  <Badge
                    variant={
                      lg.status === 'success'
                        ? 'emerald'
                        : lg.status === 'retried'
                          ? 'amber'
                          : 'danger'
                    }
                  >
                    {lg.status}
                  </Badge>
                  <span className="font-semibold text-white">
                    {lg.provider_key}.{lg.operation}
                  </span>
                </div>
                <span className="text-slate-400">
                  HTTP {lg.http_status ?? '-'} · attempts {lg.attempts} · {lg.duration_ms}ms
                  {lg.error_message ? ` · ${lg.error_message}` : ''}
                </span>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {tab === 'webhooks' && (
        <Card>
          <CardHeader>
            <CardTitle>Verified Webhook Events</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {webhookEvents.map((ev) => (
              <div
                key={ev.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-800 bg-slate-900/60 px-4 py-2.5 text-xs"
              >
                <div className="flex items-center gap-2">
                  <Badge variant={ev.signature_verified ? 'emerald' : 'danger'}>
                    {ev.signature_verified ? 'HMAC Verified' : 'Unverified'}
                  </Badge>
                  <span className="font-semibold text-white">
                    {ev.provider_key} · {ev.event_type}
                  </span>
                </div>
                <span className="font-mono text-slate-400">{ev.delivery_id}</span>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      <Modal
        open={Boolean(configuringProvider)}
        onClose={() => setConfiguringProvider(null)}
        title={`Configure ${configuringProvider?.display_name ?? ''}`}
        description="Credentials are transmitted directly to the encrypted server vault and never persisted in the browser."
      >
        <form onSubmit={handleSaveConnection} className="space-y-4">
          <div className="space-y-1">
            <label className="text-xs text-slate-300">Connection Display Name</label>
            <Input value={displayName} onChange={(e) => setDisplayName(e.target.value)} />
          </div>
          <div className="space-y-1">
            <label className="text-xs text-slate-300">Organization Config JSON</label>
            <Textarea
              rows={4}
              className="font-mono text-xs"
              value={configText}
              onChange={(e) => setConfigText(e.target.value)}
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs text-slate-300">
              Vault Credentials JSON (API key / secrets; leave `{}` for OAuth2 consent flow)
            </label>
            <Textarea
              rows={4}
              className="font-mono text-xs"
              value={secretInputText}
              onChange={(e) => setSecretInputText(e.target.value)}
            />
          </div>
          {formError && <p className="text-xs text-rose-300">{formError}</p>}
          <div className="flex justify-end gap-2">
            <Button type="button" variant="ghost" onClick={() => setConfiguringProvider(null)}>
              Cancel
            </Button>
            <Button type="submit">Save &amp; Verify</Button>
          </div>
        </form>
      </Modal>

      <Modal
        open={Boolean(actionConn)}
        onClose={() => setActionConn(null)}
        title={`Execute Action (${actionConn?.display_name ?? ''})`}
        description="Dispatches an authenticated live provider API call with retry & token refresh."
      >
        <form onSubmit={handleRunAction} className="space-y-4">
          <Input
            value={actionName}
            onChange={(e) => setActionName(e.target.value)}
            placeholder="Action name (e.g. list_messages, post_message, geocode)"
          />
          <Textarea
            rows={4}
            className="font-mono text-xs"
            value={actionParamsText}
            onChange={(e) => setActionParamsText(e.target.value)}
          />
          {actionResult && (
            <pre className="max-h-48 overflow-auto rounded-lg border border-slate-800 bg-slate-950 p-3 text-[11px] text-emerald-300">
              {actionResult}
            </pre>
          )}
          <div className="flex justify-end gap-2">
            <Button type="button" variant="ghost" onClick={() => setActionConn(null)}>
              Close
            </Button>
            <Button type="submit">Run Action</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
