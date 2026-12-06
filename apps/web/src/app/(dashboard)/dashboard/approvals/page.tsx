'use client';

import { Check, CheckSquare, X } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { ApiConnectionBar } from '@/components/modules/api-connection-bar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { DataTable } from '@/components/ui/data-table';
import { Textarea } from '@/components/ui/input';
import { Modal } from '@/components/ui/modal';
import { useAppState } from '@/context/app-state-context';
import { ApiClientError, apiRequest } from '@/lib/api-client';

interface ApprovalRow {
  id: string;
  title: string;
  module: string;
  risk_level: string;
  decision_note: string;
  status: string;
}

export default function ApprovalsPage() {
  const { pushToast } = useAppState();
  const [rows, setRows] = useState<ApprovalRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);
  const [reviewing, setReviewing] = useState<{
    item: ApprovalRow;
    decision: 'approved' | 'rejected';
  } | null>(null);
  const [note, setNote] = useState('');

  const loadApprovals = useCallback(async () => {
    setLoading(true);
    setApiError(null);
    try {
      const data = await apiRequest<ApprovalRow[]>('/api/v1/operations/approvals');
      setRows(data);
    } catch (err) {
      setApiError(
        err instanceof ApiClientError ? `${err.code}: ${err.message}` : 'Backend API unreachable.',
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadApprovals();
  }, [loadApprovals]);

  const confirmDecision = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!reviewing) return;
    await apiRequest(`/api/v1/operations/approvals/${reviewing.item.id}/decision`, {
      method: 'PATCH',
      body: JSON.stringify({
        status: reviewing.decision,
        decision_note: note.trim(),
      }),
    });
    pushToast(`Approval ${reviewing.decision}`, 'success');
    setReviewing(null);
    setNote('');
    await loadApprovals();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">Governance Approvals</h1>
        <p className="text-sm text-slate-400">
          Database-backed approval queue connected to `/api/v1/operations/approvals`.
        </p>
      </div>

      <ApiConnectionBar error={apiError} onRefresh={() => void loadApprovals()} loading={loading} />

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <CheckSquare className="h-4 w-4 text-amber-400" /> Approval Queue
          </CardTitle>
        </CardHeader>
        <CardContent>
          <DataTable
            rows={rows}
            rowKey={(r) => r.id}
            loading={loading}
            searchPlaceholder="Search approvals..."
            filterKey="status"
            filterOptions={[
              { label: 'Pending', value: 'pending' },
              { label: 'Approved', value: 'approved' },
              { label: 'Rejected', value: 'rejected' },
            ]}
            columns={[
              { key: 'title', label: 'Request' },
              { key: 'module', label: 'Module' },
              { key: 'risk_level', label: 'Risk' },
              {
                key: 'status',
                label: 'Decision',
                render: (r) => (
                  <div className="flex items-center gap-2">
                    <Badge
                      variant={
                        r.status === 'approved'
                          ? 'emerald'
                          : r.status === 'rejected'
                            ? 'danger'
                            : 'amber'
                      }
                    >
                      {r.status}
                    </Badge>
                    {r.status === 'pending' && (
                      <>
                        <Button
                          size="sm"
                          variant="emerald"
                          className="h-7 px-2 text-xs"
                          onClick={() => {
                            setNote('');
                            setReviewing({ item: r, decision: 'approved' });
                          }}
                        >
                          <Check className="h-3 w-3" />
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          className="h-7 px-2 text-xs"
                          onClick={() => {
                            setNote('');
                            setReviewing({ item: r, decision: 'rejected' });
                          }}
                        >
                          <X className="h-3 w-3" />
                        </Button>
                      </>
                    )}
                  </div>
                ),
              },
            ]}
          />
        </CardContent>
      </Card>

      <Modal
        open={reviewing !== null}
        onClose={() => setReviewing(null)}
        title={reviewing ? `${reviewing.decision}: ${reviewing.item.title}` : 'Confirm Decision'}
      >
        <form onSubmit={confirmDecision} className="space-y-4">
          <Textarea
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="Audit rationale..."
          />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setReviewing(null)}>
              Cancel
            </Button>
            <Button
              type="submit"
              variant={reviewing?.decision === 'approved' ? 'emerald' : 'danger'}
            >
              Confirm {reviewing?.decision}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
