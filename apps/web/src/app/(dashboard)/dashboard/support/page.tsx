'use client';

import { AlertTriangle, BookOpen, Headphones, Plus, Send } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { ApiConnectionBar } from '@/components/modules/api-connection-bar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { DataTable } from '@/components/ui/data-table';
import { Input, Select, Textarea } from '@/components/ui/input';
import { Drawer, Modal } from '@/components/ui/modal';
import { useAppState } from '@/context/app-state-context';
import { ApiClientError, apiRequest } from '@/lib/api-client';

interface TicketRow {
  id: string;
  ticket_number: string;
  customer_email: string;
  subject: string;
  priority: string;
  status: string;
  sla_due_at: string;
  sla_breached: boolean;
}

interface MessageRow {
  id: string;
  sender_type: string;
  body: string;
  created_at: string;
}

interface KbRow {
  id: string;
  slug: string;
  title: string;
  category: string;
  content: string;
}

interface EscalationRow {
  id: string;
  ticket_id: string;
  severity: number;
  reason: string;
  status: string;
}

interface SlaSummary {
  total_tickets: number;
  open_tickets: number;
  escalated_tickets: number;
  resolved_tickets: number;
  sla_breached_count: number;
}

const TABS = ['Tickets & SLA', 'Knowledge Base', 'Escalations'] as const;

export default function CustomerSupportPage() {
  const { pushToast } = useAppState();
  const [tab, setTab] = useState<(typeof TABS)[number]>('Tickets & SLA');
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);

  const [sla, setSla] = useState<SlaSummary | null>(null);
  const [tickets, setTickets] = useState<TicketRow[]>([]);
  const [kb, setKb] = useState<KbRow[]>([]);
  const [escalations, setEscalations] = useState<EscalationRow[]>([]);

  const [selectedTicket, setSelectedTicket] = useState<TicketRow | null>(null);
  const [messages, setMessages] = useState<MessageRow[]>([]);
  const [replyText, setReplyText] = useState('');

  const [modalKind, setModalKind] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [ticketNum, setTicketNum] = useState('');
  const [customerEmail, setCustomerEmail] = useState('');
  const [subject, setSubject] = useState('');
  const [priority, setPriority] = useState('normal');
  const [kbSlug, setKbSlug] = useState('');
  const [kbCategory, setKbCategory] = useState('General');
  const [kbContent, setKbContent] = useState('');
  const [escReason, setEscReason] = useState('');

  const loadAll = useCallback(async () => {
    setLoading(true);
    setApiError(null);
    try {
      const [s, t, k, e] = await Promise.all([
        apiRequest<SlaSummary>('/api/v1/support/sla-summary'),
        apiRequest<TicketRow[]>('/api/v1/support/tickets'),
        apiRequest<KbRow[]>('/api/v1/support/kb'),
        apiRequest<EscalationRow[]>('/api/v1/support/escalations'),
      ]);
      setSla(s);
      setTickets(t);
      setKb(k);
      setEscalations(e);
    } catch (err) {
      setApiError(
        err instanceof ApiClientError ? `${err.code}: ${err.message}` : 'Backend API unreachable.',
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const openTicket = async (ticket: TicketRow) => {
    setSelectedTicket(ticket);
    try {
      const msgs = await apiRequest<MessageRow[]>(`/api/v1/support/tickets/${ticket.id}/messages`);
      setMessages(msgs);
    } catch {
      setMessages([]);
    }
  };

  const sendReply = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedTicket || !replyText.trim()) return;
    await apiRequest(`/api/v1/support/tickets/${selectedTicket.id}/messages`, {
      method: 'POST',
      body: JSON.stringify({ sender_type: 'agent', body: replyText.trim() }),
    });
    setReplyText('');
    await openTicket(selectedTicket);
    pushToast('Reply recorded', 'success');
  };

  const resolveSelected = async () => {
    if (!selectedTicket) return;
    await apiRequest(`/api/v1/support/tickets/${selectedTicket.id}/resolve`, { method: 'PATCH' });
    setSelectedTicket(null);
    pushToast('Ticket resolved', 'success');
    await loadAll();
  };

  const escalateSelected = async () => {
    if (!selectedTicket || escReason.trim().length < 5) return;
    await apiRequest('/api/v1/support/escalations', {
      method: 'POST',
      body: JSON.stringify({ ticket_id: selectedTicket.id, severity: 4, reason: escReason.trim() }),
    });
    setEscReason('');
    setSelectedTicket(null);
    pushToast('Ticket escalated', 'warning');
    await loadAll();
  };

  const submitModal = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    try {
      if (modalKind === 'ticket') {
        await apiRequest('/api/v1/support/tickets', {
          method: 'POST',
          body: JSON.stringify({
            ticket_number: ticketNum,
            customer_email: customerEmail,
            subject,
            priority,
          }),
        });
      } else if (modalKind === 'kb') {
        await apiRequest('/api/v1/support/kb', {
          method: 'POST',
          body: JSON.stringify({
            slug: kbSlug,
            title: subject,
            category: kbCategory,
            content: kbContent,
          }),
        });
      }
      pushToast('Support record saved', 'success');
      setModalKind(null);
      setTicketNum('');
      setCustomerEmail('');
      setSubject('');
      setKbSlug('');
      setKbContent('');
      await loadAll();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Request failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Customer Support</h1>
          <p className="text-sm text-slate-400">
            Tickets, customer conversations, knowledge base, SLA tracking &amp; escalations.
          </p>
        </div>
        <div className="flex gap-2">
          <Button size="sm" onClick={() => setModalKind('ticket')}>
            <Plus className="h-4 w-4" /> Ticket
          </Button>
          <Button size="sm" variant="outline" onClick={() => setModalKind('kb')}>
            <BookOpen className="h-4 w-4" /> KB Article
          </Button>
        </div>
      </div>

      <ApiConnectionBar error={apiError} onRefresh={() => void loadAll()} loading={loading} />

      <div className="grid gap-4 sm:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Open Tickets</CardDescription>
            <CardTitle className="text-2xl text-white">{sla?.open_tickets ?? 0}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Escalated</CardDescription>
            <CardTitle className="text-2xl text-amber-300">{sla?.escalated_tickets ?? 0}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>SLA Breached</CardDescription>
            <CardTitle className="text-2xl text-rose-400">{sla?.sla_breached_count ?? 0}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>KB Articles</CardDescription>
            <CardTitle className="text-2xl text-blue-400">{kb.length}</CardTitle>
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

      {tab === 'Tickets & SLA' && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Headphones className="h-4 w-4 text-blue-400" /> Support Queue
            </CardTitle>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={tickets}
              rowKey={(r) => r.id}
              loading={loading}
              onRowClick={(r) => void openTicket(r)}
              columns={[
                { key: 'ticket_number', label: 'Ticket #' },
                { key: 'subject', label: 'Subject' },
                { key: 'customer_email', label: 'Customer' },
                { key: 'priority', label: 'Priority' },
                {
                  key: 'sla_breached',
                  label: 'SLA',
                  render: (r) => (
                    <Badge variant={r.sla_breached ? 'danger' : 'emerald'}>
                      {r.sla_breached ? 'Breached' : 'On Track'}
                    </Badge>
                  ),
                },
                { key: 'status', label: 'Status' },
              ]}
            />
          </CardContent>
        </Card>
      )}

      {tab === 'Knowledge Base' && (
        <Card>
          <CardHeader>
            <CardTitle>Knowledge Base Articles</CardTitle>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={kb}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'slug', label: 'Slug' },
                { key: 'title', label: 'Title' },
                { key: 'category', label: 'Category' },
              ]}
            />
          </CardContent>
        </Card>
      )}

      {tab === 'Escalations' && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-amber-400" /> Escalations
            </CardTitle>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={escalations}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'ticket_id', label: 'Ticket ID' },
                { key: 'severity', label: 'Severity', align: 'right' },
                { key: 'reason', label: 'Reason' },
                { key: 'status', label: 'Status' },
              ]}
            />
          </CardContent>
        </Card>
      )}

      <Drawer
        open={selectedTicket !== null}
        onClose={() => setSelectedTicket(null)}
        title={selectedTicket ? `${selectedTicket.ticket_number} — ${selectedTicket.subject}` : ''}
        subtitle={selectedTicket?.customer_email}
      >
        {selectedTicket && (
          <div className="space-y-4">
            <div className="max-h-60 space-y-2 overflow-y-auto rounded-lg border border-slate-800 bg-slate-950/60 p-3">
              {messages.length === 0 ? (
                <p className="text-xs text-slate-500">No messages recorded yet.</p>
              ) : (
                messages.map((m) => (
                  <div key={m.id} className="rounded bg-slate-900/90 p-2 text-xs">
                    <Badge variant="secondary">{m.sender_type}</Badge>
                    <p className="mt-1 text-slate-200">{m.body}</p>
                  </div>
                ))
              )}
            </div>

            <form onSubmit={sendReply} className="flex gap-2">
              <Input
                value={replyText}
                onChange={(e) => setReplyText(e.target.value)}
                placeholder="Write reply..."
              />
              <Button type="submit" size="icon" aria-label="Send reply">
                <Send className="h-4 w-4" />
              </Button>
            </form>

            <div className="space-y-2 border-t border-slate-800 pt-3">
              <Input
                value={escReason}
                onChange={(e) => setEscReason(e.target.value)}
                placeholder="Escalation reason (5+ chars)"
              />
              <div className="flex gap-2">
                <Button variant="outline" size="sm" onClick={() => void escalateSelected()}>
                  Escalate
                </Button>
                <Button variant="emerald" size="sm" onClick={() => void resolveSelected()}>
                  Resolve Ticket
                </Button>
              </div>
            </div>
          </div>
        )}
      </Drawer>

      <Modal
        open={modalKind !== null}
        onClose={() => {
          setModalKind(null);
          setFormError(null);
        }}
        title={modalKind === 'ticket' ? 'Create Support Ticket' : 'Create KB Article'}
      >
        <form onSubmit={submitModal} className="space-y-3">
          {modalKind === 'ticket' ? (
            <>
              <Input
                value={ticketNum}
                onChange={(e) => setTicketNum(e.target.value)}
                placeholder="SUP-101"
                required
              />
              <Input
                type="email"
                value={customerEmail}
                onChange={(e) => setCustomerEmail(e.target.value)}
                placeholder="customer@company.com"
                required
              />
              <Input
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                placeholder="Subject"
                required
              />
              <Select value={priority} onChange={(e) => setPriority(e.target.value)}>
                <option value="low">Low</option>
                <option value="normal">Normal</option>
                <option value="high">High</option>
                <option value="urgent">Urgent</option>
              </Select>
            </>
          ) : (
            <>
              <Input
                value={kbSlug}
                onChange={(e) => setKbSlug(e.target.value)}
                placeholder="slug-name"
                required
              />
              <Input
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                placeholder="Article title"
                required
              />
              <Input
                value={kbCategory}
                onChange={(e) => setKbCategory(e.target.value)}
                placeholder="Category"
                required
              />
              <Textarea
                value={kbContent}
                onChange={(e) => setKbContent(e.target.value)}
                placeholder="Article content..."
                required
              />
            </>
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
