'use client';

import { Check, DollarSign, Plus } from 'lucide-react';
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

interface FinanceSummary {
  accounts_receivable_total: number;
  accounts_payable_total: number;
  cash_inflow_total: number;
  cash_outflow_total: number;
  net_cash_flow: number;
  total_budget_allocated: number;
}

interface VendorRow {
  id: string;
  code: string;
  name: string;
  payment_terms: string;
}

interface CustomerRow {
  id: string;
  code: string;
  name: string;
  billing_email: string;
}

interface InvoiceRow {
  id: string;
  invoice_number: string;
  customer_id: string;
  amount: number;
  paid_amount: number;
  due_date: string;
  status: string;
}

interface ExpenseRow {
  id: string;
  vendor_id: string;
  category: string;
  amount: number;
  due_date: string;
  status: string;
}

interface PaymentRow {
  id: string;
  direction: string;
  amount: number;
  method: string;
  paid_date: string;
}

interface BudgetRow {
  id: string;
  department_id: string;
  fiscal_period: string;
  allocated_amount: number;
  spent_amount: number;
}

const TABS = [
  'Invoices (AR)',
  'Expenses (AP)',
  'Payments & Cash Flow',
  'Budgets',
  'Vendors & Customers',
] as const;

export default function FinancePage() {
  const { pushToast } = useAppState();
  const [tab, setTab] = useState<(typeof TABS)[number]>('Invoices (AR)');
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);

  const [summary, setSummary] = useState<FinanceSummary | null>(null);
  const [vendors, setVendors] = useState<VendorRow[]>([]);
  const [customers, setCustomers] = useState<CustomerRow[]>([]);
  const [invoices, setInvoices] = useState<InvoiceRow[]>([]);
  const [expenses, setExpenses] = useState<ExpenseRow[]>([]);
  const [payments, setPayments] = useState<PaymentRow[]>([]);
  const [budgets, setBudgets] = useState<BudgetRow[]>([]);

  const [modalKind, setModalKind] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [customerId, setCustomerId] = useState('');
  const [vendorId, setVendorId] = useState('');
  const [invoiceNumber, setInvoiceNumber] = useState('');
  const [amount, setAmount] = useState('5000');
  const [dueDate, setDueDate] = useState('2026-12-30');
  const [category, setCategory] = useState('Cloud Infra');
  const [paymentDirection, setPaymentDirection] = useState<'inflow' | 'outflow'>('inflow');
  const [targetInvoiceId, setTargetInvoiceId] = useState('');
  const [targetExpenseId, setTargetExpenseId] = useState('');

  const loadAll = useCallback(async () => {
    setLoading(true);
    setApiError(null);
    try {
      const [sum, v, c, i, e, p, b] = await Promise.all([
        apiRequest<FinanceSummary>('/api/v1/finance/summary'),
        apiRequest<VendorRow[]>('/api/v1/finance/vendors'),
        apiRequest<CustomerRow[]>('/api/v1/finance/customers'),
        apiRequest<InvoiceRow[]>('/api/v1/finance/invoices'),
        apiRequest<ExpenseRow[]>('/api/v1/finance/expenses'),
        apiRequest<PaymentRow[]>('/api/v1/finance/payments'),
        apiRequest<BudgetRow[]>('/api/v1/finance/budgets'),
      ]);
      setSummary(sum);
      setVendors(v);
      setCustomers(c);
      setInvoices(i);
      setExpenses(e);
      setPayments(p);
      setBudgets(b);
      if (c[0] && !customerId) setCustomerId(c[0].id);
      if (v[0] && !vendorId) setVendorId(v[0].id);
      if (i[0] && !targetInvoiceId) setTargetInvoiceId(i[0].id);
      if (e[0] && !targetExpenseId) setTargetExpenseId(e[0].id);
    } catch (err) {
      setApiError(
        err instanceof ApiClientError ? `${err.code}: ${err.message}` : 'Backend API unreachable.',
      );
    } finally {
      setLoading(false);
    }
  }, [customerId, targetExpenseId, targetInvoiceId, vendorId]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const submitForm = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    try {
      if (modalKind === 'vendor') {
        await apiRequest('/api/v1/finance/vendors', {
          method: 'POST',
          body: JSON.stringify({ code, name, email }),
        });
      } else if (modalKind === 'customer') {
        await apiRequest('/api/v1/finance/customers', {
          method: 'POST',
          body: JSON.stringify({ code, name, billing_email: email }),
        });
      } else if (modalKind === 'invoice') {
        await apiRequest('/api/v1/finance/invoices', {
          method: 'POST',
          body: JSON.stringify({
            customer_id: customerId,
            invoice_number: invoiceNumber,
            amount: Number(amount),
            due_date: dueDate,
          }),
        });
      } else if (modalKind === 'expense') {
        await apiRequest('/api/v1/finance/expenses', {
          method: 'POST',
          body: JSON.stringify({
            vendor_id: vendorId,
            category,
            amount: Number(amount),
            due_date: dueDate,
          }),
        });
      } else if (modalKind === 'payment') {
        await apiRequest('/api/v1/finance/payments', {
          method: 'POST',
          body: JSON.stringify({
            direction: paymentDirection,
            invoice_id: paymentDirection === 'inflow' ? targetInvoiceId : null,
            expense_id: paymentDirection === 'outflow' ? targetExpenseId : null,
            amount: Number(amount),
          }),
        });
      }
      pushToast('Finance record saved', 'success');
      setModalKind(null);
      setCode('');
      setName('');
      setEmail('');
      setInvoiceNumber('');
      await loadAll();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Request failed');
    }
  };

  const approveExpense = async (id: string) => {
    try {
      await apiRequest(`/api/v1/finance/expenses/${id}/approve`, { method: 'PATCH' });
      pushToast('Expense approved', 'success');
      await loadAll();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Approval failed', 'danger');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Financial Management</h1>
          <p className="text-sm text-slate-400">
            Invoices (AR), expenses (AP), payments, vendors, customers, budgets &amp; cash flow.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button size="sm" onClick={() => setModalKind('invoice')}>
            <Plus className="h-4 w-4" /> Invoice
          </Button>
          <Button size="sm" variant="outline" onClick={() => setModalKind('expense')}>
            <Plus className="h-4 w-4" /> Expense
          </Button>
          <Button size="sm" variant="outline" onClick={() => setModalKind('payment')}>
            <DollarSign className="h-4 w-4" /> Payment
          </Button>
        </div>
      </div>

      <ApiConnectionBar error={apiError} onRefresh={() => void loadAll()} loading={loading} />

      <div className="grid gap-4 sm:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Accounts Receivable</CardDescription>
            <CardTitle className="text-2xl text-blue-400">
              ${(summary?.accounts_receivable_total ?? 0).toLocaleString()}
            </CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Accounts Payable</CardDescription>
            <CardTitle className="text-2xl text-amber-300">
              ${(summary?.accounts_payable_total ?? 0).toLocaleString()}
            </CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Net Cash Flow</CardDescription>
            <CardTitle className="text-2xl text-emerald-400">
              ${(summary?.net_cash_flow ?? 0).toLocaleString()}
            </CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Budgets Allocated</CardDescription>
            <CardTitle className="text-2xl text-white">
              ${(summary?.total_budget_allocated ?? 0).toLocaleString()}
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

      {tab === 'Invoices (AR)' && (
        <Card>
          <CardHeader>
            <CardTitle>Invoices</CardTitle>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={invoices}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'invoice_number', label: 'Invoice #' },
                {
                  key: 'amount',
                  label: 'Total',
                  align: 'right',
                  render: (r) => `$${r.amount.toLocaleString()}`,
                },
                {
                  key: 'paid_amount',
                  label: 'Paid',
                  align: 'right',
                  render: (r) => `$${r.paid_amount.toLocaleString()}`,
                },
                { key: 'due_date', label: 'Due' },
                {
                  key: 'status',
                  label: 'Status',
                  render: (r) => (
                    <Badge variant={r.status === 'paid' ? 'emerald' : 'amber'}>{r.status}</Badge>
                  ),
                },
              ]}
            />
          </CardContent>
        </Card>
      )}

      {tab === 'Expenses (AP)' && (
        <Card>
          <CardHeader>
            <CardTitle>Expenses</CardTitle>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={expenses}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'category', label: 'Category' },
                {
                  key: 'amount',
                  label: 'Amount',
                  align: 'right',
                  render: (r) => `$${r.amount.toLocaleString()}`,
                },
                { key: 'due_date', label: 'Due' },
                {
                  key: 'status',
                  label: 'Status',
                  render: (r) => (
                    <div className="flex items-center gap-2">
                      <Badge variant={r.status === 'paid' ? 'emerald' : 'amber'}>{r.status}</Badge>
                      {r.status === 'pending' && (
                        <Button
                          size="sm"
                          variant="emerald"
                          onClick={() => void approveExpense(r.id)}
                        >
                          <Check className="h-3.5 w-3.5" /> Approve
                        </Button>
                      )}
                    </div>
                  ),
                },
              ]}
            />
          </CardContent>
        </Card>
      )}

      {tab === 'Payments & Cash Flow' && (
        <Card>
          <CardHeader>
            <CardTitle>Payments Ledger</CardTitle>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={payments}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'direction', label: 'Direction' },
                {
                  key: 'amount',
                  label: 'Amount',
                  align: 'right',
                  render: (r) => `$${r.amount.toLocaleString()}`,
                },
                { key: 'method', label: 'Method' },
                { key: 'paid_date', label: 'Paid Date' },
              ]}
            />
          </CardContent>
        </Card>
      )}

      {tab === 'Budgets' && (
        <Card>
          <CardHeader>
            <CardTitle>Department Budgets</CardTitle>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={budgets}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'department_id', label: 'Department ID' },
                { key: 'fiscal_period', label: 'Period' },
                {
                  key: 'allocated_amount',
                  label: 'Allocated',
                  align: 'right',
                  render: (r) => `$${r.allocated_amount.toLocaleString()}`,
                },
                {
                  key: 'spent_amount',
                  label: 'Spent',
                  align: 'right',
                  render: (r) => `$${r.spent_amount.toLocaleString()}`,
                },
              ]}
            />
          </CardContent>
        </Card>
      )}

      {tab === 'Vendors & Customers' && (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Vendors ({vendors.length})</CardTitle>
              <Button size="sm" onClick={() => setModalKind('vendor')}>
                <Plus className="h-3.5 w-3.5" /> Vendor
              </Button>
            </CardHeader>
            <CardContent>
              <DataTable
                rows={vendors}
                rowKey={(r) => r.id}
                loading={loading}
                columns={[
                  { key: 'code', label: 'Code' },
                  { key: 'name', label: 'Vendor' },
                  { key: 'payment_terms', label: 'Terms' },
                ]}
              />
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Customers ({customers.length})</CardTitle>
              <Button size="sm" onClick={() => setModalKind('customer')}>
                <Plus className="h-3.5 w-3.5" /> Customer
              </Button>
            </CardHeader>
            <CardContent>
              <DataTable
                rows={customers}
                rowKey={(r) => r.id}
                loading={loading}
                columns={[
                  { key: 'code', label: 'Code' },
                  { key: 'name', label: 'Customer' },
                  { key: 'billing_email', label: 'Billing Email' },
                ]}
              />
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
          {(modalKind === 'vendor' || modalKind === 'customer') && (
            <>
              <Input
                value={code}
                onChange={(e) => setCode(e.target.value)}
                placeholder="Code"
                required
              />
              <Input
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Name"
                required
              />
              <Input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="Email"
                required={modalKind === 'customer'}
              />
            </>
          )}
          {modalKind === 'invoice' && (
            <>
              <Select value={customerId} onChange={(e) => setCustomerId(e.target.value)} required>
                <option value="">Select customer</option>
                {customers.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </Select>
              <Input
                value={invoiceNumber}
                onChange={(e) => setInvoiceNumber(e.target.value)}
                placeholder="INV-1001"
                required
              />
              <Input
                type="number"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                required
              />
              <Input type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
            </>
          )}
          {modalKind === 'expense' && (
            <>
              <Select value={vendorId} onChange={(e) => setVendorId(e.target.value)} required>
                <option value="">Select vendor</option>
                {vendors.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.name}
                  </option>
                ))}
              </Select>
              <Input
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                placeholder="Category"
                required
              />
              <Input
                type="number"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                required
              />
              <Input type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
            </>
          )}
          {modalKind === 'payment' && (
            <>
              <Select
                value={paymentDirection}
                onChange={(e) => setPaymentDirection(e.target.value as 'inflow' | 'outflow')}
              >
                <option value="inflow">Inflow (Invoice)</option>
                <option value="outflow">Outflow (Expense)</option>
              </Select>
              {paymentDirection === 'inflow' ? (
                <Select
                  value={targetInvoiceId}
                  onChange={(e) => setTargetInvoiceId(e.target.value)}
                  required
                >
                  <option value="">Select invoice</option>
                  {invoices.map((i) => (
                    <option key={i.id} value={i.id}>
                      {i.invoice_number} (${i.amount})
                    </option>
                  ))}
                </Select>
              ) : (
                <Select
                  value={targetExpenseId}
                  onChange={(e) => setTargetExpenseId(e.target.value)}
                  required
                >
                  <option value="">Select expense</option>
                  {expenses.map((ex) => (
                    <option key={ex.id} value={ex.id}>
                      {ex.category} (${ex.amount})
                    </option>
                  ))}
                </Select>
              )}
              <Input
                type="number"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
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
