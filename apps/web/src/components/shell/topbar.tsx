'use client';

import Link from 'next/link';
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
  const {
    organizations,
    activeOrg,
    setActiveOrgId,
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

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-3 border-b border-slate-800/80 bg-[#060B1A]/90 px-4 backdrop-blur-md lg:px-6">
      <div className="flex items-center gap-3">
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
            <span className="max-w-[140px] truncate font-medium">{activeOrg.name}</span>
            <Badge variant="outline" className="hidden sm:inline-flex">
              {activeOrg.plan}
            </Badge>
            <ChevronDown className="h-3.5 w-3.5 text-slate-500" />
          </button>

          {orgMenuOpen && (
            <div className="aura-glass absolute left-0 mt-2 w-64 rounded-xl border border-slate-700/80 p-2 shadow-2xl">
              <p className="px-2 py-1 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                Workspaces
              </p>
              <div className="space-y-1">
                {organizations.map((org) => (
                  <button
                    key={org.id}
                    type="button"
                    onClick={() => {
                      setActiveOrgId(org.id);
                      setOrgMenuOpen(false);
                    }}
                    className="flex w-full items-center justify-between rounded-lg px-2.5 py-2 text-left text-sm text-slate-200 transition hover:bg-slate-800/80"
                  >
                    <div>
                      <div className="font-medium">{org.name}</div>
                      <div className="text-[11px] text-slate-400">
                        {org.plan} · {org.region}
                      </div>
                    </div>
                    {org.id === activeOrg.id && <Check className="h-4 w-4 text-emerald-400" />}
                  </button>
                ))}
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
          <span className="flex-1 text-left text-xs">Search modules, deals, people...</span>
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

        {/* Notifications */}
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
                  Notification Centre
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
                {notifications.map((n) => (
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
                      <span className="text-xs font-medium text-white">{n.title}</span>
                      <span className="text-[10px] text-slate-500">{n.time}</span>
                    </div>
                    <p className="mt-1 text-xs text-slate-400">{n.detail}</p>
                  </button>
                ))}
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
              AK
            </div>
            <span className="hidden text-xs font-medium sm:inline">Alex Mercer</span>
            <ChevronDown className="h-3.5 w-3.5 text-slate-500" />
          </button>

          {profileOpen && (
            <div className="aura-glass absolute right-0 mt-2 w-56 rounded-xl border border-slate-700/80 p-2 shadow-2xl">
              <div className="border-b border-slate-800 px-2.5 py-2">
                <p className="text-xs font-semibold text-white">Alex Mercer</p>
                <p className="text-[11px] text-slate-400">Owner · alex@techaura.dev</p>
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
                <Link
                  href="/login"
                  onClick={() => setProfileOpen(false)}
                  className="block rounded-lg px-2.5 py-1.5 text-xs text-rose-300 hover:bg-slate-800/80"
                >
                  Sign out
                </Link>
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
