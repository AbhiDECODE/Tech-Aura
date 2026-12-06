'use client';

import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react';
import {
  INITIAL_AGENTS,
  INITIAL_APPROVALS,
  INITIAL_CAMPAIGNS,
  INITIAL_DEALS,
  INITIAL_EMPLOYEES,
  INITIAL_INVOICES,
  INITIAL_NOTIFICATIONS,
  INITIAL_ORGANIZATIONS,
  type AgentDefinition,
  type ApprovalItem,
  type CampaignRecord,
  type DealRecord,
  type EmployeeRecord,
  type InvoiceRecord,
  type NotificationItem,
  type OrganizationProfile,
} from '@/data/os-data';

export interface ToastNotice {
  id: string;
  title: string;
  tone: 'info' | 'success' | 'warning' | 'danger';
}

interface AppStateContextValue {
  organizations: readonly OrganizationProfile[];
  activeOrg: OrganizationProfile;
  setActiveOrgId: (id: string) => void;
  addOrganization: (
    org: Omit<OrganizationProfile, 'id' | 'financialSeries' | 'departmentExpenses'>,
  ) => void;
  notifications: readonly NotificationItem[];
  unreadCount: number;
  markNotificationRead: (id: string) => void;
  markAllNotificationsRead: () => void;
  approvals: readonly ApprovalItem[];
  pendingApprovalsCount: number;
  decideApproval: (id: string, decision: 'Approved' | 'Rejected', note?: string) => void;
  employees: readonly EmployeeRecord[];
  addEmployee: (emp: Omit<EmployeeRecord, 'id'>) => void;
  invoices: readonly InvoiceRecord[];
  addInvoice: (inv: Omit<InvoiceRecord, 'id'>) => void;
  deals: readonly DealRecord[];
  addDeal: (deal: Omit<DealRecord, 'id'>) => void;
  advanceDealStage: (id: string) => void;
  campaigns: readonly CampaignRecord[];
  addCampaign: (cmp: Omit<CampaignRecord, 'id'>) => void;
  agents: readonly AgentDefinition[];
  toggleAgentStatus: (id: string) => void;
  addAgent: (agent: Omit<AgentDefinition, 'id' | 'runsToday' | 'successRate'>) => void;
  searchOpen: boolean;
  setSearchOpen: (open: boolean) => void;
  ceoDrawerOpen: boolean;
  setCeoDrawerOpen: (open: boolean) => void;
  toasts: readonly ToastNotice[];
  pushToast: (title: string, tone?: ToastNotice['tone']) => void;
  dismissToast: (id: string) => void;
}

const AppStateContext = createContext<AppStateContextValue | null>(null);

const STAGE_ORDER: readonly DealRecord['stage'][] = [
  'Discovery',
  'Qualified',
  'Proposal',
  'Negotiation',
  'Closed Won',
];

export function AppStateProvider({ children }: { children: ReactNode }) {
  const [organizations, setOrganizations] = useState<OrganizationProfile[]>([
    ...INITIAL_ORGANIZATIONS,
  ]);
  const [activeOrgId, setActiveOrgId] = useState<string>(INITIAL_ORGANIZATIONS[0]!.id);
  const [notifications, setNotifications] = useState<NotificationItem[]>([
    ...INITIAL_NOTIFICATIONS,
  ]);
  const [approvals, setApprovals] = useState<ApprovalItem[]>([...INITIAL_APPROVALS]);
  const [employees, setEmployees] = useState<EmployeeRecord[]>([...INITIAL_EMPLOYEES]);
  const [invoices, setInvoices] = useState<InvoiceRecord[]>([...INITIAL_INVOICES]);
  const [deals, setDeals] = useState<DealRecord[]>([...INITIAL_DEALS]);
  const [campaigns, setCampaigns] = useState<CampaignRecord[]>([...INITIAL_CAMPAIGNS]);
  const [agents, setAgents] = useState<AgentDefinition[]>([...INITIAL_AGENTS]);
  const [searchOpen, setSearchOpen] = useState(false);
  const [ceoDrawerOpen, setCeoDrawerOpen] = useState(false);
  const [toasts, setToasts] = useState<ToastNotice[]>([]);

  const dismissToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const pushToast = useCallback((title: string, tone: ToastNotice['tone'] = 'info') => {
    const id = `toast_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`;
    setToasts((prev) => [...prev, { id, title, tone }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 3600);
  }, []);

  const activeOrg = useMemo(
    () => organizations.find((o) => o.id === activeOrgId) ?? organizations[0]!,
    [organizations, activeOrgId],
  );

  const addOrganization = useCallback(
    (org: Omit<OrganizationProfile, 'id' | 'financialSeries' | 'departmentExpenses'>) => {
      const template = INITIAL_ORGANIZATIONS[0]!;
      const created: OrganizationProfile = {
        ...org,
        id: `org_${Date.now()}`,
        financialSeries: template.financialSeries,
        departmentExpenses: template.departmentExpenses,
      };
      setOrganizations((prev) => [created, ...prev]);
      setActiveOrgId(created.id);
      pushToast(`Workspace "${created.name}" provisioned (UI state)`, 'success');
    },
    [pushToast],
  );

  const markNotificationRead = useCallback((id: string) => {
    setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, read: true } : n)));
  }, []);

  const markAllNotificationsRead = useCallback(() => {
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
  }, []);

  const decideApproval = useCallback(
    (id: string, decision: 'Approved' | 'Rejected', note?: string) => {
      setApprovals((prev) =>
        prev.map((item) =>
          item.id === id ? { ...item, status: decision, note: note || item.note } : item,
        ),
      );
      pushToast(
        `Approval ${decision.toLowerCase()} (local session state)`,
        decision === 'Approved' ? 'success' : 'warning',
      );
    },
    [pushToast],
  );

  const addEmployee = useCallback(
    (emp: Omit<EmployeeRecord, 'id'>) => {
      setEmployees((prev) => [{ ...emp, id: `emp_${Date.now()}` }, ...prev]);
      pushToast(`Added ${emp.name} to directory`, 'success');
    },
    [pushToast],
  );

  const addInvoice = useCallback(
    (inv: Omit<InvoiceRecord, 'id'>) => {
      setInvoices((prev) => [{ ...inv, id: `inv_${Date.now()}` }, ...prev]);
      pushToast(`Created invoice ${inv.invoiceNumber}`, 'success');
    },
    [pushToast],
  );

  const addDeal = useCallback(
    (deal: Omit<DealRecord, 'id'>) => {
      setDeals((prev) => [{ ...deal, id: `deal_${Date.now()}` }, ...prev]);
      pushToast(`Created deal for ${deal.account}`, 'success');
    },
    [pushToast],
  );

  const advanceDealStage = useCallback(
    (id: string) => {
      setDeals((prev) =>
        prev.map((d) => {
          if (d.id !== id) return d;
          const idx = STAGE_ORDER.indexOf(d.stage);
          const nextStage = STAGE_ORDER[Math.min(idx + 1, STAGE_ORDER.length - 1)]!;
          const nextProb = Math.min(100, d.probability + 20);
          return { ...d, stage: nextStage, probability: nextProb };
        }),
      );
      pushToast('Deal stage updated', 'info');
    },
    [pushToast],
  );

  const addCampaign = useCallback(
    (cmp: Omit<CampaignRecord, 'id'>) => {
      setCampaigns((prev) => [{ ...cmp, id: `cmp_${Date.now()}` }, ...prev]);
      pushToast(`Launched campaign "${cmp.name}"`, 'success');
    },
    [pushToast],
  );

  const toggleAgentStatus = useCallback(
    (id: string) => {
      setAgents((prev) =>
        prev.map((a) =>
          a.id === id ? { ...a, status: a.status === 'Active' ? 'Paused' : 'Active' } : a,
        ),
      );
      pushToast('Agent status updated', 'info');
    },
    [pushToast],
  );

  const addAgent = useCallback(
    (agent: Omit<AgentDefinition, 'id' | 'runsToday' | 'successRate'>) => {
      setAgents((prev) => [
        { ...agent, id: `agt_${Date.now()}`, runsToday: 0, successRate: 100 },
        ...prev,
      ]);
      pushToast(`Deployed agent "${agent.name}"`, 'success');
    },
    [pushToast],
  );

  const unreadCount = useMemo(() => notifications.filter((n) => !n.read).length, [notifications]);
  const pendingApprovalsCount = useMemo(
    () => approvals.filter((a) => a.status === 'Pending').length,
    [approvals],
  );

  const value = useMemo<AppStateContextValue>(
    () => ({
      organizations,
      activeOrg,
      setActiveOrgId,
      addOrganization,
      notifications,
      unreadCount,
      markNotificationRead,
      markAllNotificationsRead,
      approvals,
      pendingApprovalsCount,
      decideApproval,
      employees,
      addEmployee,
      invoices,
      addInvoice,
      deals,
      addDeal,
      advanceDealStage,
      campaigns,
      addCampaign,
      agents,
      toggleAgentStatus,
      addAgent,
      searchOpen,
      setSearchOpen,
      ceoDrawerOpen,
      setCeoDrawerOpen,
      toasts,
      pushToast,
      dismissToast,
    }),
    [
      organizations,
      activeOrg,
      addOrganization,
      notifications,
      unreadCount,
      markNotificationRead,
      markAllNotificationsRead,
      approvals,
      pendingApprovalsCount,
      decideApproval,
      employees,
      addEmployee,
      invoices,
      addInvoice,
      deals,
      addDeal,
      advanceDealStage,
      campaigns,
      addCampaign,
      agents,
      toggleAgentStatus,
      addAgent,
      searchOpen,
      ceoDrawerOpen,
      toasts,
      pushToast,
      dismissToast,
    ],
  );

  return <AppStateContext.Provider value={value}>{children}</AppStateContext.Provider>;
}

export function useAppState(): AppStateContextValue {
  const ctx = useContext(AppStateContext);
  if (!ctx) {
    throw new Error('useAppState must be used inside AppStateProvider');
  }
  return ctx;
}
