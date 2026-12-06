'use client';

import { ArrowRight, Briefcase, Plus } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { ApiConnectionBar } from '@/components/modules/api-connection-bar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { DataTable } from '@/components/ui/data-table';
import { Input, Select, Textarea } from '@/components/ui/input';
import { Modal } from '@/components/ui/modal';
import { useAppState } from '@/context/app-state-context';
import { ApiClientError, apiRequest } from '@/lib/api-client';

interface LeadRow {
  id: string;
  company_name: string;
  contact_name: string;
  email: string;
  source: string;
  status: string;
}

interface ContactRow {
  id: string;
  full_name: string;
  email: string;
  account_name: string;
  title: string;
}

interface PipelineRow {
  id: string;
  name: string;
  stages: string[];
}

interface DealRow {
  id: string;
  pipeline_id: string;
  account_name: string;
  title: string;
  stage: string;
  value: number;
  probability: number;
}

interface FollowUpRow {
  id: string;
  deal_id: string;
  due_date: string;
  note: string;
  status: string;
}

interface QuotationRow {
  id: string;
  deal_id: string;
  quote_number: string;
  amount: number;
  valid_until: string;
  status: string;
}

interface InteractionRow {
  id: string;
  deal_id: string;
  channel: string;
  summary: string;
  created_at: string;
}

const TABS = [
  'Deals & Pipelines',
  'Leads',
  'Contacts',
  'Quotations',
  'Follow-ups & History',
] as const;

export default function CrmPage() {
  const { pushToast } = useAppState();
  const [tab, setTab] = useState<(typeof TABS)[number]>('Deals & Pipelines');
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);

  const [leads, setLeads] = useState<LeadRow[]>([]);
  const [contacts, setContacts] = useState<ContactRow[]>([]);
  const [pipelines, setPipelines] = useState<PipelineRow[]>([]);
  const [deals, setDeals] = useState<DealRow[]>([]);
  const [followUps, setFollowUps] = useState<FollowUpRow[]>([]);
  const [quotes, setQuotes] = useState<QuotationRow[]>([]);
  const [interactions, setInteractions] = useState<InteractionRow[]>([]);

  const [modalKind, setModalKind] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  const [pipelineName, setPipelineName] = useState('Enterprise Sales');
  const [selectedPipelineId, setSelectedPipelineId] = useState('');
  const [selectedDealId, setSelectedDealId] = useState('');
  const [accountName, setAccountName] = useState('');
  const [dealTitle, setDealTitle] = useState('');
  const [dealValue, setDealValue] = useState('50000');
  const [companyName, setCompanyName] = useState('');
  const [personName, setPersonName] = useState('');
  const [email, setEmail] = useState('');
  const [quoteNumber, setQuoteNumber] = useState('');
  const [note, setNote] = useState('');

  const loadAll = useCallback(async () => {
    setLoading(true);
    setApiError(null);
    try {
      const [l, c, p, d, f, q, i] = await Promise.all([
        apiRequest<LeadRow[]>('/api/v1/crm/leads'),
        apiRequest<ContactRow[]>('/api/v1/crm/contacts'),
        apiRequest<PipelineRow[]>('/api/v1/crm/pipelines'),
        apiRequest<DealRow[]>('/api/v1/crm/deals'),
        apiRequest<FollowUpRow[]>('/api/v1/crm/follow-ups'),
        apiRequest<QuotationRow[]>('/api/v1/crm/quotations'),
        apiRequest<InteractionRow[]>('/api/v1/crm/interactions'),
      ]);
      setLeads(l);
      setContacts(c);
      setPipelines(p);
      setDeals(d);
      setFollowUps(f);
      setQuotes(q);
      setInteractions(i);
      if (p[0] && !selectedPipelineId) setSelectedPipelineId(p[0].id);
      if (d[0] && !selectedDealId) setSelectedDealId(d[0].id);
    } catch (err) {
      setApiError(
        err instanceof ApiClientError ? `${err.code}: ${err.message}` : 'Backend API unreachable.',
      );
    } finally {
      setLoading(false);
    }
  }, [selectedDealId, selectedPipelineId]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const submitForm = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    try {
      if (modalKind === 'pipeline') {
        await apiRequest('/api/v1/crm/pipelines', {
          method: 'POST',
          body: JSON.stringify({ name: pipelineName }),
        });
      } else if (modalKind === 'deal') {
        const pipe = pipelines.find((p) => p.id === selectedPipelineId) ?? pipelines[0];
        await apiRequest('/api/v1/crm/deals', {
          method: 'POST',
          body: JSON.stringify({
            pipeline_id: pipe?.id ?? '',
            account_name: accountName,
            title: dealTitle,
            stage: pipe?.stages[0] ?? 'Discovery',
            value: Number(dealValue),
          }),
        });
      } else if (modalKind === 'lead') {
        await apiRequest('/api/v1/crm/leads', {
          method: 'POST',
          body: JSON.stringify({
            company_name: companyName,
            contact_name: personName,
            email,
          }),
        });
      } else if (modalKind === 'contact') {
        await apiRequest('/api/v1/crm/contacts', {
          method: 'POST',
          body: JSON.stringify({
            full_name: personName,
            email,
            account_name: accountName,
          }),
        });
      } else if (modalKind === 'quote') {
        await apiRequest('/api/v1/crm/quotations', {
          method: 'POST',
          body: JSON.stringify({
            deal_id: selectedDealId,
            quote_number: quoteNumber,
            amount: Number(dealValue),
            valid_until: '2027-01-31',
          }),
        });
      } else if (modalKind === 'followup') {
        await apiRequest('/api/v1/crm/follow-ups', {
          method: 'POST',
          body: JSON.stringify({
            deal_id: selectedDealId,
            due_date: '2026-12-20',
            note,
          }),
        });
      } else if (modalKind === 'interaction') {
        await apiRequest('/api/v1/crm/interactions', {
          method: 'POST',
          body: JSON.stringify({
            deal_id: selectedDealId,
            channel: 'call',
            summary: note,
          }),
        });
      }
      pushToast('CRM record persisted', 'success');
      setModalKind(null);
      setAccountName('');
      setDealTitle('');
      setCompanyName('');
      setPersonName('');
      setEmail('');
      setQuoteNumber('');
      setNote('');
      await loadAll();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Request failed');
    }
  };

  const advanceDeal = async (deal: DealRow) => {
    const pipe = pipelines.find((p) => p.id === deal.pipeline_id);
    if (!pipe) return;
    const idx = pipe.stages.indexOf(deal.stage);
    const nextStage = pipe.stages[Math.min(idx + 1, pipe.stages.length - 1)];
    if (!nextStage || nextStage === deal.stage) return;
    try {
      await apiRequest(`/api/v1/crm/deals/${deal.id}/stage`, {
        method: 'PATCH',
        body: JSON.stringify({
          stage: nextStage,
          probability: Math.min(100, deal.probability + 20),
        }),
      });
      pushToast(`Deal moved to ${nextStage}`, 'info');
      await loadAll();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Stage update failed', 'danger');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">CRM &amp; Revenue</h1>
          <p className="text-sm text-slate-400">
            Leads, contacts, sales pipelines, deals, follow-ups, quotations &amp; interaction log.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button size="sm" variant="outline" onClick={() => setModalKind('pipeline')}>
            <Plus className="h-4 w-4" /> Pipeline
          </Button>
          <Button size="sm" onClick={() => setModalKind('deal')}>
            <Plus className="h-4 w-4" /> Deal
          </Button>
          <Button size="sm" variant="outline" onClick={() => setModalKind('lead')}>
            <Plus className="h-4 w-4" /> Lead
          </Button>
        </div>
      </div>

      <ApiConnectionBar error={apiError} onRefresh={() => void loadAll()} loading={loading} />

      <div className="grid gap-4 sm:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Pipeline Value</CardDescription>
            <CardTitle className="text-2xl text-white">
              ${deals.reduce((s, d) => s + d.value, 0).toLocaleString()}
            </CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Leads</CardDescription>
            <CardTitle className="text-2xl text-blue-400">{leads.length}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Contacts</CardDescription>
            <CardTitle className="text-2xl text-violet-400">{contacts.length}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Quotations</CardDescription>
            <CardTitle className="text-2xl text-emerald-400">{quotes.length}</CardTitle>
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

      {tab === 'Deals & Pipelines' && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Briefcase className="h-4 w-4 text-violet-400" /> Deals ({deals.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={deals}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'account_name', label: 'Account' },
                { key: 'title', label: 'Opportunity' },
                {
                  key: 'value',
                  label: 'Value',
                  align: 'right',
                  render: (r) => `$${r.value.toLocaleString()}`,
                },
                {
                  key: 'stage',
                  label: 'Stage',
                  render: (r) => <Badge variant="violet">{r.stage}</Badge>,
                },
                {
                  key: 'id',
                  label: 'Action',
                  sortable: false,
                  render: (r) => (
                    <Button size="sm" variant="outline" onClick={() => void advanceDeal(r)}>
                      Advance <ArrowRight className="h-3 w-3" />
                    </Button>
                  ),
                },
              ]}
            />
          </CardContent>
        </Card>
      )}

      {tab === 'Leads' && (
        <Card>
          <CardHeader>
            <CardTitle>Leads</CardTitle>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={leads}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'company_name', label: 'Company' },
                { key: 'contact_name', label: 'Contact' },
                { key: 'email', label: 'Email' },
                { key: 'source', label: 'Source' },
                { key: 'status', label: 'Status' },
              ]}
            />
          </CardContent>
        </Card>
      )}

      {tab === 'Contacts' && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Contacts</CardTitle>
            <Button size="sm" onClick={() => setModalKind('contact')}>
              <Plus className="h-3.5 w-3.5" /> Add Contact
            </Button>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={contacts}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'full_name', label: 'Name' },
                { key: 'account_name', label: 'Account' },
                { key: 'email', label: 'Email' },
                { key: 'title', label: 'Title' },
              ]}
            />
          </CardContent>
        </Card>
      )}

      {tab === 'Quotations' && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Quotations</CardTitle>
            <Button size="sm" onClick={() => setModalKind('quote')}>
              <Plus className="h-3.5 w-3.5" /> New Quote
            </Button>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={quotes}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'quote_number', label: 'Quote #' },
                {
                  key: 'amount',
                  label: 'Amount',
                  align: 'right',
                  render: (r) => `$${r.amount.toLocaleString()}`,
                },
                { key: 'valid_until', label: 'Valid Until' },
                { key: 'status', label: 'Status' },
              ]}
            />
          </CardContent>
        </Card>
      )}

      {tab === 'Follow-ups & History' && (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Follow-ups ({followUps.length})</CardTitle>
              <Button size="sm" onClick={() => setModalKind('followup')}>
                <Plus className="h-3.5 w-3.5" /> Follow-up
              </Button>
            </CardHeader>
            <CardContent className="space-y-2">
              {followUps.map((f) => (
                <div key={f.id} className="rounded-lg border border-slate-800 p-3 text-xs">
                  <div className="font-medium text-white">{f.note}</div>
                  <div className="text-slate-400">
                    Due {f.due_date} · {f.status}
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Interactions ({interactions.length})</CardTitle>
              <Button size="sm" onClick={() => setModalKind('interaction')}>
                <Plus className="h-3.5 w-3.5" /> Log Call/Note
              </Button>
            </CardHeader>
            <CardContent className="space-y-2">
              {interactions.map((i) => (
                <div key={i.id} className="rounded-lg border border-slate-800 p-3 text-xs">
                  <Badge variant="secondary">{i.channel}</Badge>
                  <p className="mt-1 text-slate-200">{i.summary}</p>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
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
          {modalKind === 'pipeline' && (
            <Input
              value={pipelineName}
              onChange={(e) => setPipelineName(e.target.value)}
              placeholder="Pipeline name"
              required
            />
          )}
          {modalKind === 'deal' && (
            <>
              <Select
                value={selectedPipelineId}
                onChange={(e) => setSelectedPipelineId(e.target.value)}
                required
              >
                <option value="">Select pipeline</option>
                {pipelines.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </Select>
              <Input
                value={accountName}
                onChange={(e) => setAccountName(e.target.value)}
                placeholder="Account name"
                required
              />
              <Input
                value={dealTitle}
                onChange={(e) => setDealTitle(e.target.value)}
                placeholder="Deal title"
                required
              />
              <Input
                type="number"
                value={dealValue}
                onChange={(e) => setDealValue(e.target.value)}
                required
              />
            </>
          )}
          {modalKind === 'lead' && (
            <>
              <Input
                value={companyName}
                onChange={(e) => setCompanyName(e.target.value)}
                placeholder="Company"
                required
              />
              <Input
                value={personName}
                onChange={(e) => setPersonName(e.target.value)}
                placeholder="Contact name"
                required
              />
              <Input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="Email"
                required
              />
            </>
          )}
          {modalKind === 'contact' && (
            <>
              <Input
                value={personName}
                onChange={(e) => setPersonName(e.target.value)}
                placeholder="Full name"
                required
              />
              <Input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="Email"
                required
              />
              <Input
                value={accountName}
                onChange={(e) => setAccountName(e.target.value)}
                placeholder="Account name"
                required
              />
            </>
          )}
          {['quote', 'followup', 'interaction'].includes(modalKind ?? '') && (
            <Select
              value={selectedDealId}
              onChange={(e) => setSelectedDealId(e.target.value)}
              required
            >
              <option value="">Select deal</option>
              {deals.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.account_name} — {d.title}
                </option>
              ))}
            </Select>
          )}
          {modalKind === 'quote' && (
            <>
              <Input
                value={quoteNumber}
                onChange={(e) => setQuoteNumber(e.target.value)}
                placeholder="QT-101"
                required
              />
              <Input
                type="number"
                value={dealValue}
                onChange={(e) => setDealValue(e.target.value)}
                required
              />
            </>
          )}
          {(modalKind === 'followup' || modalKind === 'interaction') && (
            <Textarea
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="Summary or follow-up note"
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
