'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import {
  Bell,
  Building2,
  Check,
  ChevronDown,
  Menu,
  Plus,
  Search,
  Sparkles,
  User,
} from 'lucide-react';
import { useState } from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { useAppState } from '@/context/app-state-context';

export function Topbar({ onOpenMobileNav }: { onOpenMobileNav: () => void }) {
  const router = useRouter();
  const {
    organizations,
    activeOrg,
    orgContext,
    userProfile,
    switchOrganization,
    signOutSession,
    notifications,
    unreadCount,
    markNotificationRead,
    markAllNotificationsRead,
    setSearchOpen,
    setCeoDrawerOpen,
  } = useAppState();

  const [orgMenuOpen, setOrgMenuOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);

  const initials = (userProfile?.full_name || userProfile?.email || 'TA').slice(0, 2).toUpperCase();

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-2 border-b border-slate-800/80 bg-[#060B1A]/90 px-3 backdrop-blur-md sm:gap-3 sm:px-4 lg:px-6">
      <div className="flex min-w-0 items-center gap-2 sm:gap-3">
        <button
          type="button"
          onClick={onOpenMobileNav}
          aria-label="Open navigation menu"
          className="rounded-lg border border-slate-800 bg-slate-900/70 p-2 text-slate-300 hover:bg-slate-800 lg:hidden"
        >
          <Menu className="h-4 w-4" />
        </button>

        {/* Organization Switcher */}
        <div className="relative">
          <button
            type="button"
            onClick={() => {
              setOrgMenuOpen((v) => !v);
              setNotifOpen(false);
              setProfileOpen(false);
            }}
            aria-label="Switch organization"
            className="flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-900/70 px-3 py-1.5 text-sm text-slate-200 transition hover:border-slate-700 hover:bg-slate-900"
          >
            <Building2 className="h-4 w-4 text-blue-400" />
            <span className="max-w-[96px] truncate font-medium sm:max-w-[140px]">
              {activeOrg?.name ?? 'Select Workspace'}
            </span>
            {activeOrg && (
              <Badge variant="outline" className="hidden capitalize sm:inline-flex">
                {activeOrg.plan}
              </Badge>
            )}
            <ChevronDown className="h-3.5 w-3.5 text-slate-500" />
          </button>

          {orgMenuOpen && (
            <div className="aura-glass absolute left-0 mt-2 w-64 rounded-xl border border-slate-700/80 p-2 shadow-2xl">
              <p className="px-2 py-1 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                Organizations ({organizations.length})
              </p>
              <div className="space-y-1">
                {organizations.length === 0 ? (
                  <p className="px-2.5 py-2 text-xs text-slate-400">
                    Sign in or provision an organization to switch workspaces.
                  </p>
                ) : (
                  organizations.map((item) => (
                    <button
                      key={item.organization.id}
                      type="button"
                      onClick={() => {
                        setOrgMenuOpen(false);
                        void switchOrganization(item.organization.id);
                      }}
                      className="flex w-full items-center justify-between rounded-lg px-2.5 py-2 text-left text-sm text-slate-200 transition hover:bg-slate-800/80"
                    >
                      <div>
                        <div className="font-medium">{item.organization.name}</div>
                        <div className="text-[11px] text-slate-400">
                          {item.role_name} · {item.organization.region}
                        </div>
                      </div>
                      {item.organization.id === activeOrg?.id && (
                        <Check className="h-4 w-4 text-emerald-400" />
                      )}
                    </button>
                  ))
                )}
              </div>
              <div className="mt-2 border-t border-slate-800 pt-2">
                <Link
                  href="/onboarding"
                  onClick={() => setOrgMenuOpen(false)}
                  className="flex items-center gap-2 rounded-lg px-2.5 py-1.5 text-xs font-medium text-blue-400 hover:bg-slate-800/80"
                >
                  <Plus className="h-3.5 w-3.5" /> Provision new workspace
                </Link>
              </div>
            </div>
          )}
        </div>

        {/* Global Search Trigger */}
        <button
          type="button"
          onClick={() => setSearchOpen(true)}
          aria-label="Open global search"
          className="hidden items-center gap-3 rounded-lg border border-slate-800 bg-slate-950/70 px-3 py-1.5 text-sm text-slate-400 transition hover:border-slate-700 hover:text-slate-200 md:flex md:w-72"
        >
          <Search className="h-4 w-4 text-slate-500" />
          <span className="flex-1 text-left text-xs">Search modules &amp; workspace...</span>
          <kbd className="rounded border border-slate-700 bg-slate-900 px-1.5 py-0.5 text-[10px] text-slate-400">
            Ctrl K
          </kbd>
        </button>
      </div>

      <div className="flex items-center gap-2">
        <Button
          variant="ghost"
          size="icon"
          onClick={() => setSearchOpen(true)}
          aria-label="Search"
          className="md:hidden"
        >
          <Search className="h-4 w-4" />
        </Button>

        <Button
          variant="violet"
          size="sm"
          onClick={() => setCeoDrawerOpen(true)}
          className="hidden sm:inline-flex"
        >
          <Sparkles className="h-3.5 w-3.5" />
          <span>AI CEO</span>
        </Button>

        {/* Notifications (live Audit Logs) */}
        <div className="relative">
          <button
            type="button"
            onClick={() => {
              setNotifOpen((v) => !v);
              setOrgMenuOpen(false);
              setProfileOpen(false);
            }}
            aria-label="Open notifications"
            className="relative rounded-lg border border-slate-800 bg-slate-900/70 p-2 text-slate-300 transition hover:border-slate-700 hover:text-white"
          >
            <Bell className="h-4 w-4" />
            {unreadCount > 0 && (
              <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-blue-500 text-[10px] font-bold text-white">
                {unreadCount}
              </span>
            )}
          </button>

          {notifOpen && (
            <div className="aura-glass absolute right-0 mt-2 w-80 rounded-xl border border-slate-700/80 p-3 shadow-2xl">
              <div className="mb-2 flex items-center justify-between">
                <span className="font-display text-sm font-semibold text-white">
                  Audit &amp; Activity Feed
                </span>
                <button
                  type="button"
                  onClick={markAllNotificationsRead}
                  className="text-xs text-blue-400 hover:underline"
                >
                  Mark all read
                </button>
              </div>
              <div className="space-y-2">
                {notifications.length === 0 ? (
                  <p className="py-4 text-center text-xs text-slate-400">
                    No recent audit events loaded.
                  </p>
                ) : (
                  notifications.map((n) => (
                    <button
                      key={n.id}
                      type="button"
                      onClick={() => markNotificationRead(n.id)}
                      className={`w-full rounded-lg border p-2.5 text-left transition ${
                        n.read
                          ? 'border-slate-800/60 bg-slate-900/40 opacity-70'
                          : 'border-blue-500/30 bg-slate-900/90'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-medium text-white">{n.action}</span>
                        <span className="text-[10px] text-slate-500">
                          {new Date(n.created_at).toLocaleTimeString()}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-slate-400">Resource: {n.resource_type}</p>
                    </button>
                  ))
                )}
              </div>
            </div>
          )}
        </div>

        {/* Profile Menu */}
        <div className="relative">
          <button
            type="button"
            onClick={() => {
              setProfileOpen((v) => !v);
              setNotifOpen(false);
              setOrgMenuOpen(false);
            }}
            aria-label="Open profile menu"
            className="flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-900/70 px-2.5 py-1.5 text-sm text-slate-200 transition hover:border-slate-700"
          >
            <div className="flex h-6 w-6 items-center justify-center rounded-full bg-gradient-to-br from-blue-500 to-violet-600 text-xs font-semibold text-white">
              {initials}
            </div>
            <span className="hidden text-xs font-medium sm:inline">
              {userProfile?.full_name || userProfile?.email || 'Guest Session'}
            </span>
            <ChevronDown className="h-3.5 w-3.5 text-slate-500" />
          </button>

          {profileOpen && (
            <div className="aura-glass absolute right-0 mt-2 w-56 rounded-xl border border-slate-700/80 p-2 shadow-2xl">
              <div className="border-b border-slate-800 px-2.5 py-2">
                <p className="text-xs font-semibold text-white">
                  {userProfile?.full_name || 'Unauthenticated'}
                </p>
                <p className="text-[11px] text-slate-400">
                  {orgContext ? `${orgContext.role_slug} · ` : ''}
                  {userProfile?.email ?? 'Sign in at /login'}
                </p>
              </div>
              <div className="mt-1 space-y-1">
                <Link
                  href="/dashboard/settings"
                  onClick={() => setProfileOpen(false)}
                  className="flex items-center gap-2 rounded-lg px-2.5 py-1.5 text-xs text-slate-300 hover:bg-slate-800/80 hover:text-white"
                >
                  <User className="h-3.5 w-3.5" /> Workspace Settings
                </Link>
                <Link
                  href="/onboarding"
                  onClick={() => setProfileOpen(false)}
                  className="block rounded-lg px-2.5 py-1.5 text-xs text-slate-300 hover:bg-slate-800/80 hover:text-white"
                >
                  Organization Onboarding
                </Link>
                <button
                  type="button"
                  onClick={() => {
                    setProfileOpen(false);
                    void signOutSession().then(() => router.push('/login'));
                  }}
                  className="block w-full rounded-lg px-2.5 py-1.5 text-left text-xs text-rose-300 hover:bg-slate-800/80"
                >
                  Sign out
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
