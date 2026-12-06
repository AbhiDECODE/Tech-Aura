'use client';

import { CheckCircle2, Plug, Search } from 'lucide-react';
import { useState } from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Modal } from '@/components/ui/modal';
import { useAppState } from '@/context/app-state-context';

interface IntegrationConnector {
  id: string;
  name: string;
  category: 'Data & Storage' | 'Finance' | 'CRM' | 'Messaging';
  description: string;
  connected: boolean;
}

const INITIAL_CONNECTORS: IntegrationConnector[] = [
  {
    id: 'int_supabase',
    name: 'Supabase Auth & Storage',
    category: 'Data & Storage',
    description: 'JWT identity verification and tenant-isolated S3 object vault.',
    connected: true,
  },
  {
    id: 'int_stripe',
    name: 'Stripe Billing & Treasury',
    category: 'Finance',
    description: 'Real-time MRR sync, invoice webhooks, and payout reconciliation.',
    connected: true,
  },
  {
    id: 'int_slack',
    name: 'Slack Enterprise Grid',
    category: 'Messaging',
    description: 'Interactive approval buttons and executive AI anomaly alerts.',
    connected: false,
  },
  {
    id: 'int_hubspot',
    name: 'HubSpot CRM',
    category: 'CRM',
    description: 'Two-way deal pipeline and lifecycle attribution sync.',
    connected: false,
  },
  {
    id: 'int_postgres',
    name: 'PostgreSQL Warehouse',
    category: 'Data & Storage',
    description: 'Read-replica sync for cross-module executive BI cohorts.',
    connected: true,
  },
  {
    id: 'int_gusto',
    name: 'Gusto Payroll & HRIS',
    category: 'Finance',
    description: 'Automated headcount roster and payroll journal sync.',
    connected: false,
  },
];

export default function IntegrationsPage() {
  const { pushToast } = useAppState();
  const [connectors, setConnectors] = useState<IntegrationConnector[]>(INITIAL_CONNECTORS);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');
  const [configuring, setConfiguring] = useState<IntegrationConnector | null>(null);
  const [webhookUrl, setWebhookUrl] = useState('https://api.example.com/webhooks/techaura');
  const [error, setError] = useState<string | null>(null);

  const visible = connectors.filter((c) => {
    if (category !== 'All' && c.category !== category) return false;
    if (!search.trim()) return true;
    const q = search.toLowerCase();
    return c.name.toLowerCase().includes(q) || c.description.toLowerCase().includes(q);
  });

  const saveConnection = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!webhookUrl.startsWith('https://')) {
      setError('Endpoint URL must start with https://');
      return;
    }
    if (!configuring) return;
    setConnectors((prev) =>
      prev.map((c) => (c.id === configuring.id ? { ...c, connected: true } : c)),
    );
    pushToast(`Connected ${configuring.name}`, 'success');
    setConfiguring(null);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">Integrations Marketplace</h1>
        <p className="text-sm text-slate-400">
          Manage enterprise connectors, webhook endpoints, and tenant data sync pipelines.
        </p>
      </div>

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
          {['All', 'Data & Storage', 'Finance', 'CRM', 'Messaging'].map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setCategory(cat)}
              className={`rounded-md px-3 py-1 text-xs font-medium ${
                category === cat
                  ? 'bg-blue-600/25 text-blue-300 border border-blue-500/40'
                  : 'bg-slate-900/70 text-slate-400 border border-slate-800 hover:text-white'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {visible.length === 0 ? (
        <Card className="p-10 text-center text-sm text-slate-400">
          No connectors match your search.
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {visible.map((conn) => (
            <Card key={conn.id} className="flex flex-col justify-between">
              <CardHeader>
                <div className="flex items-center justify-between gap-2">
                  <Plug className="h-4 w-4 text-blue-400" />
                  <Badge variant={conn.connected ? 'emerald' : 'secondary'}>
                    {conn.connected ? 'Connected' : 'Available'}
                  </Badge>
                </div>
                <CardTitle className="mt-2">{conn.name}</CardTitle>
                <CardDescription>{conn.description}</CardDescription>
              </CardHeader>
              <CardContent className="flex items-center justify-between">
                <span className="text-xs text-slate-500">{conn.category}</span>
                <Button
                  size="sm"
                  variant={conn.connected ? 'outline' : 'default'}
                  onClick={() => {
                    setError(null);
                    setConfiguring(conn);
                  }}
                >
                  {conn.connected ? (
                    <>
                      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" /> Configure
                    </>
                  ) : (
                    'Connect'
                  )}
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      <Modal
        open={configuring !== null}
        onClose={() => setConfiguring(null)}
        title={configuring ? `Configure ${configuring.name}` : 'Configure Connector'}
        description="Provide HTTPS callback endpoint (frontend preview; store secrets server-side in production)."
      >
        <form onSubmit={saveConnection} className="space-y-4">
          <div className="space-y-1.5">
            <label htmlFor="webhookUrl" className="text-xs font-medium text-slate-300">
              Webhook / Sync URL
            </label>
            <Input
              id="webhookUrl"
              value={webhookUrl}
              onChange={(e) => setWebhookUrl(e.target.value)}
            />
          </div>
          {error && (
            <p role="alert" className="text-xs text-rose-300">
              {error}
            </p>
          )}
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setConfiguring(null)}>
              Cancel
            </Button>
            <Button type="submit">Save Connector</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
