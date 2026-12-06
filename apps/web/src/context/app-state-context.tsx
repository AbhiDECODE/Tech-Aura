'use client';

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import {
  apiRequest,
  clearApiCredentials,
  getStoredApiCredentials,
  setStoredApiCredentials,
} from '@/lib/api-client';
import { isSupabaseConfigured } from '@/lib/env';
import { createSupabaseBrowserClient } from '@/lib/supabase/client';

export interface ToastNotice {
  id: string;
  title: string;
  tone: 'info' | 'success' | 'warning' | 'danger';
}

export interface ApiOrganization {
  id: string;
  slug: string;
  name: string;
  plan: string;
  region: string;
  status: string;
  created_at: string;
}

export interface ApiOrganizationSummary {
  organization: ApiOrganization;
  role_slug: string;
  role_name: string;
}

export interface ApiOrganizationContext {
  organization_id: string;
  organization_slug: string;
  user_id: string;
  email: string;
  role_id: string;
  role_slug: string;
  department_id: string | null;
  permissions: string[];
}

export interface ApiUserProfile {
  id: string;
  supabase_user_id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  created_at: string;
}

export interface ApiAuditNotification {
  id: string;
  action: string;
  resource_type: string;
  created_at: string;
  read: boolean;
}

interface AppStateContextValue {
  organizations: readonly ApiOrganizationSummary[];
  activeOrg: ApiOrganization | null;
  orgContext: ApiOrganizationContext | null;
  userProfile: ApiUserProfile | null;
  workspaceLoading: boolean;
  workspaceError: string | null;
  refreshWorkspace: () => Promise<void>;
  switchOrganization: (orgId: string) => Promise<void>;
  signOutSession: () => Promise<void>;
  notifications: readonly ApiAuditNotification[];
  unreadCount: number;
  markNotificationRead: (id: string) => void;
  markAllNotificationsRead: () => void;
  pendingApprovalsCount: number;
  searchOpen: boolean;
  setSearchOpen: (open: boolean) => void;
  ceoDrawerOpen: boolean;
  setCeoDrawerOpen: (open: boolean) => void;
  toasts: readonly ToastNotice[];
  pushToast: (title: string, tone?: ToastNotice['tone']) => void;
  dismissToast: (id: string) => void;
}

const AppStateContext = createContext<AppStateContextValue | null>(null);

export function AppStateProvider({ children }: { children: ReactNode }) {
  const [organizations, setOrganizations] = useState<ApiOrganizationSummary[]>([]);
  const [orgContext, setOrgContext] = useState<ApiOrganizationContext | null>(null);
  const [userProfile, setUserProfile] = useState<ApiUserProfile | null>(null);
  const [notifications, setNotifications] = useState<ApiAuditNotification[]>([]);
  const [readIds, setReadIds] = useState<Set<string>>(new Set());
  const [pendingApprovalsCount, setPendingApprovalsCount] = useState(0);
  const [workspaceLoading, setWorkspaceLoading] = useState(false);
  const [workspaceError, setWorkspaceError] = useState<string | null>(null);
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

  const refreshWorkspace = useCallback(async () => {
    const creds = getStoredApiCredentials();
    if (!creds.token && !isSupabaseConfigured()) {
      setOrganizations([]);
      setOrgContext(null);
      setUserProfile(null);
      setPendingApprovalsCount(0);
      setNotifications([]);
      setWorkspaceError(null);
      return;
    }

    setWorkspaceLoading(true);
    setWorkspaceError(null);
    try {
      const [me, orgs] = await Promise.all([
        apiRequest<ApiUserProfile>('/api/v1/users/me'),
        apiRequest<ApiOrganizationSummary[]>('/api/v1/organizations'),
      ]);
      setUserProfile(me);
      setOrganizations(orgs);

      if (orgs.length > 0) {
        const ctx = await apiRequest<ApiOrganizationContext>('/api/v1/organizations/context');
        setOrgContext(ctx);
        setStoredApiCredentials(creds.token, ctx.organization_id);

        if (ctx.permissions.includes('operations:read')) {
          const approvals = await apiRequest<{ status: string }[]>('/api/v1/operations/approvals');
          setPendingApprovalsCount(approvals.filter((a) => a.status === 'pending').length);
        } else {
          setPendingApprovalsCount(0);
        }

        if (ctx.permissions.includes('audit:read')) {
          const logs = await apiRequest<
            { id: string; action: string; resource_type: string; created_at: string }[]
          >('/api/v1/audit-logs?limit=6');
          setNotifications(
            logs.map((l) => ({
              ...l,
              read: readIds.has(l.id),
            })),
          );
        }
      } else {
        setOrgContext(null);
        setPendingApprovalsCount(0);
      }
    } catch (err) {
      setWorkspaceError(err instanceof Error ? err.message : 'Unable to load workspace');
    } finally {
      setWorkspaceLoading(false);
    }
  }, [readIds]);

  useEffect(() => {
    void refreshWorkspace();
  }, [refreshWorkspace]);

  const switchOrganization = useCallback(
    async (orgId: string) => {
      const creds = getStoredApiCredentials();
      setStoredApiCredentials(creds.token, orgId);
      await refreshWorkspace();
      pushToast('Active organization switched', 'info');
    },
    [pushToast, refreshWorkspace],
  );

  const signOutSession = useCallback(async () => {
    if (isSupabaseConfigured()) {
      try {
        const supabase = createSupabaseBrowserClient();
        await supabase.auth.signOut();
      } catch {
        // Ignore sign-out errors on unconfigured clients.
      }
    }
    clearApiCredentials();
    setOrganizations([]);
    setOrgContext(null);
    setUserProfile(null);
    setNotifications([]);
    setPendingApprovalsCount(0);
    pushToast('Signed out', 'info');
  }, [pushToast]);

  const markNotificationRead = useCallback((id: string) => {
    setReadIds((prev) => new Set(prev).add(id));
    setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, read: true } : n)));
  }, []);

  const markAllNotificationsRead = useCallback(() => {
    setReadIds((prev) => {
      const next = new Set(prev);
      for (const n of notifications) next.add(n.id);
      return next;
    });
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
  }, [notifications]);

  const activeOrg = useMemo(() => {
    if (!orgContext) return organizations[0]?.organization ?? null;
    return (
      organizations.find((o) => o.organization.id === orgContext.organization_id)?.organization ??
      organizations[0]?.organization ??
      null
    );
  }, [organizations, orgContext]);

  const unreadCount = useMemo(() => notifications.filter((n) => !n.read).length, [notifications]);

  const value = useMemo<AppStateContextValue>(
    () => ({
      organizations,
      activeOrg,
      orgContext,
      userProfile,
      workspaceLoading,
      workspaceError,
      refreshWorkspace,
      switchOrganization,
      signOutSession,
      notifications,
      unreadCount,
      markNotificationRead,
      markAllNotificationsRead,
      pendingApprovalsCount,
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
      orgContext,
      userProfile,
      workspaceLoading,
      workspaceError,
      refreshWorkspace,
      switchOrganization,
      signOutSession,
      notifications,
      unreadCount,
      markNotificationRead,
      markAllNotificationsRead,
      pendingApprovalsCount,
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
