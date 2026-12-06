'use client';

import { Plus, Workflow } from 'lucide-react';
import { useState } from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { DataTable, type ColumnDef } from '@/components/ui/data-table';
import { Input, Select } from '@/components/ui/input';
import { Modal } from '@/components/ui/modal';
import { useAppState } from '@/context/app-state-context';

interface AutomationRule {
  id: string;
  name: string;
  trigger: string;
  action: string;
  executions: number;
  status: 'Enabled' | 'Disabled';
}

const INITIAL_RULES: AutomationRule[] = [
  {
    id: 'aut_1',
    name: 'High-Value Spend Escalation',
    trigger: 'Finance.InvoiceCreated (amount > $10,000)',
    action: 'Create Approval + Notify CFO in Slack',
    executions: 34,
    status: 'Enabled',
  },
  {
    id: 'aut_2',
    name: 'New Hire IT & Policy Provisioning',
    trigger: 'HR.EmployeeJoined',
    action: 'Dispatch HR Onboarding Agent + Storage Folder',
    executions: 18,
    status: 'Enabled',
  },
  {
    id: 'aut_3',
    name: 'Stalled Enterprise Trial Alert',
    trigger: 'CRM.TrialInactive (days >= 5)',
    action: 'Assign CSM Follow-up + Draft AI Email',
    executions: 9,
    status: 'Disabled',
  },
];

export default function AutomationStudioPage() {
  const { pushToast } = useAppState();
  const [rules, setRules] = useState<AutomationRule[]>(INITIAL_RULES);
  const [modalOpen, setModalOpen] = useState(false);
  const [name, setName] = useState('');
  const [trigger, setTrigger] = useState('CRM.DealStageChanged');
  const [action, setAction] = useState('');
  const [error, setError] = useState<string | null>(null);

  const toggleRule = (id: string) => {
    setRules((prev) =>
      prev.map((r) =>
        r.id === id ? { ...r, status: r.status === 'Enabled' ? 'Disabled' : 'Enabled' } : r,
      ),
    );
    pushToast('Automation rule state updated', 'info');
  };

  const columns: ColumnDef<AutomationRule>[] = [
    { key: 'name', label: 'Rule Name' },
    {
      key: 'trigger',
      label: 'Event Trigger',
      render: (r) => <span className="font-mono text-xs text-blue-300">{r.trigger}</span>,
    },
    { key: 'action', label: 'Downstream Action' },
    { key: 'executions', label: 'Runs', align: 'right' },
    {
      key: 'status',
      label: 'Status',
      render: (r) => (
        <div className="flex items-center gap-2">
          <Badge variant={r.status === 'Enabled' ? 'emerald' : 'secondary'}>{r.status}</Badge>
          <Button size="sm" variant="outline" onClick={() => toggleRule(r.id)}>
            {r.status === 'Enabled' ? 'Disable' : 'Enable'}
          </Button>
        </div>
      ),
    },
  ];

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (name.trim().length < 3 || action.trim().length < 5) {
      setError('Rule name (3+ chars) and action (5+ chars) are required.');
      return;
    }
    setRules((prev) => [
      {
        id: `aut_${Date.now()}`,
        name: name.trim(),
        trigger,
        action: action.trim(),
        executions: 0,
        status: 'Enabled',
      },
      ...prev,
    ]);
    pushToast(`Created automation "${name.trim()}"`, 'success');
    setName('');
    setAction('');
    setModalOpen(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Automation Studio</h1>
          <p className="text-sm text-slate-400">
            Orchestrate event-driven triggers executed by Redis background workers.
          </p>
        </div>
        <Button onClick={() => setModalOpen(true)}>
          <Plus className="h-4 w-4" /> New Automation
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Workflow className="h-4 w-4 text-blue-400" /> Active Workflow Rules
          </CardTitle>
        </CardHeader>
        <CardContent>
          <DataTable
            rows={rules}
            columns={columns}
            rowKey={(r) => r.id}
            searchPlaceholder="Search workflow rules..."
            filterKey="status"
            filterOptions={[
              { label: 'Enabled', value: 'Enabled' },
              { label: 'Disabled', value: 'Disabled' },
            ]}
          />
        </CardContent>
      </Card>

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Create Automation Rule"
        description="Define an event trigger and worker action."
      >
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="space-y-1.5">
            <label htmlFor="ruleName" className="text-xs font-medium text-slate-300">
              Rule Name
            </label>
            <Input
              id="ruleName"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Auto-sync Closed Won to Finance"
            />
          </div>
          <div className="space-y-1.5">
            <label htmlFor="ruleTrigger" className="text-xs font-medium text-slate-300">
              Event Trigger
            </label>
            <Select id="ruleTrigger" value={trigger} onChange={(e) => setTrigger(e.target.value)}>
              <option value="CRM.DealStageChanged">CRM.DealStageChanged</option>
              <option value="Finance.InvoiceOverdue">Finance.InvoiceOverdue</option>
              <option value="Support.TicketEscalated">Support.TicketEscalated</option>
              <option value="HR.LeaveRequested">HR.LeaveRequested</option>
            </Select>
          </div>
          <div className="space-y-1.5">
            <label htmlFor="ruleAction" className="text-xs font-medium text-slate-300">
              Worker Action
            </label>
            <Input
              id="ruleAction"
              value={action}
              onChange={(e) => setAction(e.target.value)}
              placeholder="Generate onboarding invoice & notify account owner"
            />
          </div>
          {error && (
            <p role="alert" className="text-xs text-rose-300">
              {error}
            </p>
          )}
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Save Rule</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
