'use client';

import { Megaphone, Plus } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { ApiConnectionBar } from '@/components/modules/api-connection-bar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { DataTable } from '@/components/ui/data-table';
import { Input, Select } from '@/components/ui/input';
import { Modal } from '@/components/ui/modal';
import { useAppState } from '@/context/app-state-context';
import { ApiClientError, apiRequest } from '@/lib/api-client';

interface CampaignRow {
  id: string;
  name: string;
  channel: string;
  budget: number;
  spend: number;
  leads_generated: number;
  ctr_percent: number;
  status: string;
}

interface ContentRow {
  id: string;
  title: string;
  content_type: string;
  publish_date: string;
  status: string;
}

interface AssetRow {
  id: string;
  name: string;
  asset_type: string;
  storage_key: string;
}

interface EmailRow {
  id: string;
  subject: string;
  recipients_count: number;
  open_rate: number;
  status: string;
}

const TABS = ['Campaigns & Performance', 'Content Planning', 'Assets', 'Email Campaigns'] as const;

export default function MarketingPage() {
  const { pushToast } = useAppState();
  const [tab, setTab] = useState<(typeof TABS)[number]>('Campaigns & Performance');
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);

  const [campaigns, setCampaigns] = useState<CampaignRow[]>([]);
  const [contentItems, setContentItems] = useState<ContentRow[]>([]);
  const [assets, setAssets] = useState<AssetRow[]>([]);
  const [emails, setEmails] = useState<EmailRow[]>([]);

  const [modalKind, setModalKind] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [name, setName] = useState('');
  const [channel, setChannel] = useState('webinars');
  const [budget, setBudget] = useState('15000');
  const [selectedCampId, setSelectedCampId] = useState('');
  const [pubDate, setPubDate] = useState('2026-12-20');
  const [recipients, setRecipients] = useState('1500');

  const loadAll = useCallback(async () => {
    setLoading(true);
    setApiError(null);
    try {
      const [c, cnt, ast, eml] = await Promise.all([
        apiRequest<CampaignRow[]>('/api/v1/marketing/campaigns'),
        apiRequest<ContentRow[]>('/api/v1/marketing/content'),
        apiRequest<AssetRow[]>('/api/v1/marketing/assets'),
        apiRequest<EmailRow[]>('/api/v1/marketing/emails'),
      ]);
      setCampaigns(c);
      setContentItems(cnt);
      setAssets(ast);
      setEmails(eml);
      if (c[0] && !selectedCampId) setSelectedCampId(c[0].id);
    } catch (err) {
      setApiError(
        err instanceof ApiClientError ? `${err.code}: ${err.message}` : 'Backend API unreachable.',
      );
    } finally {
      setLoading(false);
    }
  }, [selectedCampId]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const submitForm = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    try {
      if (modalKind === 'campaign') {
        await apiRequest('/api/v1/marketing/campaigns', {
          method: 'POST',
          body: JSON.stringify({ name, channel, budget: Number(budget) }),
        });
      } else if (modalKind === 'content') {
        await apiRequest('/api/v1/marketing/content', {
          method: 'POST',
          body: JSON.stringify({
            campaign_id: selectedCampId || null,
            title: name,
            content_type: 'webinar',
            publish_date: pubDate,
          }),
        });
      } else if (modalKind === 'asset') {
        await apiRequest('/api/v1/marketing/assets', {
          method: 'POST',
          body: JSON.stringify({
            campaign_id: selectedCampId || null,
            name,
            asset_type: 'deck',
            object_path: `${name.toLowerCase().replace(/\s+/g, '-')}.pdf`,
          }),
        });
      } else if (modalKind === 'email') {
        await apiRequest('/api/v1/marketing/emails', {
          method: 'POST',
          body: JSON.stringify({
            campaign_id: selectedCampId,
            subject: name,
            recipients_count: Number(recipients),
          }),
        });
      }
      pushToast('Marketing record persisted', 'success');
      setModalKind(null);
      setName('');
      await loadAll();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Request failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Marketing Studio</h1>
          <p className="text-sm text-slate-400">
            Campaigns, content planning, marketing assets, email sends &amp; performance telemetry.
          </p>
        </div>
        <Button size="sm" onClick={() => setModalKind('campaign')}>
          <Plus className="h-4 w-4" /> Campaign
        </Button>
      </div>

      <ApiConnectionBar error={apiError} onRefresh={() => void loadAll()} loading={loading} />

      <div className="grid gap-4 sm:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Campaigns</CardDescription>
            <CardTitle className="text-2xl text-white">{campaigns.length}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Total Spend</CardDescription>
            <CardTitle className="text-2xl text-blue-400">
              ${campaigns.reduce((s, c) => s + c.spend, 0).toLocaleString()}
            </CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Leads Generated</CardDescription>
            <CardTitle className="text-2xl text-emerald-400">
              {campaigns.reduce((s, c) => s + c.leads_generated, 0)}
            </CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Assets &amp; Content</CardDescription>
            <CardTitle className="text-2xl text-violet-400">
              {assets.length + contentItems.length}
            </CardTitle>
          </CardHeader>
        </Card>
      </div>

      <div className="flex flex-wrap gap-1.5 border-b border-slate-800 pb-3">
        {TABS.map((t) => (
          <button
            key={t}
            type="button"
            onClick={() => setTab(t)}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
              tab === t
                ? 'bg-blue-600/25 text-blue-200 border border-blue-500/40'
                : 'text-slate-400 hover:bg-slate-900 hover:text-white'
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === 'Campaigns & Performance' && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Megaphone className="h-4 w-4 text-blue-400" /> Campaigns
            </CardTitle>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={campaigns}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'name', label: 'Campaign' },
                { key: 'channel', label: 'Channel' },
                {
                  key: 'budget',
                  label: 'Budget',
                  align: 'right',
                  render: (r) => `$${r.budget.toLocaleString()}`,
                },
                { key: 'leads_generated', label: 'Leads', align: 'right' },
                {
                  key: 'ctr_percent',
                  label: 'CTR',
                  align: 'right',
                  render: (r) => `${r.ctr_percent}%`,
                },
                {
                  key: 'status',
                  label: 'Status',
                  render: (r) => (
                    <Badge variant={r.status === 'active' ? 'emerald' : 'secondary'}>
                      {r.status}
                    </Badge>
                  ),
                },
              ]}
            />
          </CardContent>
        </Card>
      )}

      {tab === 'Content Planning' && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Content Calendar</CardTitle>
            <Button size="sm" onClick={() => setModalKind('content')}>
              <Plus className="h-3.5 w-3.5" /> Plan Content
            </Button>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={contentItems}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'title', label: 'Title' },
                { key: 'content_type', label: 'Type' },
                { key: 'publish_date', label: 'Publish Date' },
                { key: 'status', label: 'Status' },
              ]}
            />
          </CardContent>
        </Card>
      )}

      {tab === 'Assets' && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Marketing Assets</CardTitle>
            <Button size="sm" onClick={() => setModalKind('asset')}>
              <Plus className="h-3.5 w-3.5" /> Register Asset
            </Button>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={assets}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'name', label: 'Name' },
                { key: 'asset_type', label: 'Type' },
                { key: 'storage_key', label: 'Storage Key' },
              ]}
            />
          </CardContent>
        </Card>
      )}

      {tab === 'Email Campaigns' && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Email Blasts</CardTitle>
            <Button size="sm" onClick={() => setModalKind('email')}>
              <Plus className="h-3.5 w-3.5" /> Schedule Email
            </Button>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={emails}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'subject', label: 'Subject' },
                { key: 'recipients_count', label: 'Recipients', align: 'right' },
                {
                  key: 'open_rate',
                  label: 'Open Rate',
                  align: 'right',
                  render: (r) => `${r.open_rate}%`,
                },
                { key: 'status', label: 'Status' },
              ]}
            />
          </CardContent>
        </Card>
      )}

      <Modal
        open={modalKind !== null}
        onClose={() => {
          setModalKind(null);
          setFormError(null);
        }}
        title={`Create ${modalKind ?? ''}`}
      >
        <form onSubmit={submitForm} className="space-y-3">
          {modalKind !== 'campaign' && (
            <Select
              value={selectedCampId}
              onChange={(e) => setSelectedCampId(e.target.value)}
              required={modalKind === 'email'}
            >
              <option value="">Select campaign</option>
              {campaigns.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </Select>
          )}
          <Input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder={modalKind === 'email' ? 'Email subject' : 'Title / Name'}
            required
          />
          {modalKind === 'campaign' && (
            <>
              <Select value={channel} onChange={(e) => setChannel(e.target.value)}>
                <option value="webinars">Webinars</option>
                <option value="linkedin">LinkedIn</option>
                <option value="search">Search</option>
                <option value="email">Email</option>
                <option value="lifecycle">Lifecycle</option>
              </Select>
              <Input
                type="number"
                value={budget}
                onChange={(e) => setBudget(e.target.value)}
                required
              />
            </>
          )}
          {modalKind === 'content' && (
            <Input type="date" value={pubDate} onChange={(e) => setPubDate(e.target.value)} />
          )}
          {modalKind === 'email' && (
            <Input
              type="number"
              value={recipients}
              onChange={(e) => setRecipients(e.target.value)}
              required
            />
          )}
          {formError && <p className="text-xs text-rose-300">{formError}</p>}
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setModalKind(null)}>
              Cancel
            </Button>
            <Button type="submit">Save</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
