'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { ChevronLeft, ChevronRight, Sparkles, X } from 'lucide-react';
import { NAV_ITEMS, NAV_SECTIONS } from '@/components/shell/nav-config';
import { useAppState } from '@/context/app-state-context';
import { cn } from '@/lib/utils';

interface SidebarProps {
  collapsed: boolean;
  onToggleCollapse: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export function Sidebar({ collapsed, onToggleCollapse, mobileOpen, onCloseMobile }: SidebarProps) {
  const pathname = usePathname();
  const { pendingApprovalsCount } = useAppState();

  const renderLinks = (isMobile: boolean) => (
    <div className="flex h-full flex-col">
      <div className="flex h-16 items-center justify-between border-b border-slate-800/80 px-4">
        <Link href="/dashboard" className="flex items-center gap-2.5" onClick={onCloseMobile}>
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-blue-500 to-violet-600 shadow-lg shadow-blue-950/60">
            <Sparkles className="h-4 w-4 text-white" />
          </div>
          {(!collapsed || isMobile) && (
            <div className="leading-none">
              <span className="font-display text-sm font-bold tracking-wider text-white">
                TECH AURA
              </span>
              <span className="mt-0.5 block text-[10px] font-medium uppercase tracking-widest text-blue-400">
                Business OS
              </span>
            </div>
          )}
        </Link>

        {isMobile ? (
          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Close navigation menu"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        ) : (
          <button
            type="button"
            onClick={onToggleCollapse}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            className="hidden rounded-lg p-1.5 text-slate-400 transition hover:bg-slate-800 hover:text-white lg:inline-flex"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        )}
      </div>

      <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4" aria-label="Primary">
        {NAV_SECTIONS.map((section) => {
          const items = NAV_ITEMS.filter((i) => i.section === section);
          return (
            <div key={section} className="space-y-1">
              {(!collapsed || isMobile) && (
                <p className="px-2.5 pb-1 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
                  {section}
                </p>
              )}
              {items.map((item) => {
                const active =
                  item.href === '/dashboard'
                    ? pathname === '/dashboard'
                    : pathname.startsWith(item.href);
                const Icon = item.icon;
                return (
                  <Link
                    key={item.id}
                    href={item.href}
                    onClick={onCloseMobile}
                    title={collapsed && !isMobile ? item.label : undefined}
                    className={cn(
                      'group flex items-center justify-between rounded-lg px-2.5 py-2 text-sm font-medium transition-all duration-150',
                      active
                        ? 'bg-gradient-to-r from-blue-600/25 to-violet-600/15 text-white border border-blue-500/30 shadow-xs'
                        : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-100 border border-transparent',
                    )}
                  >
                    <span className="flex items-center gap-2.5 truncate">
                      <Icon
                        className={cn(
                          'h-4 w-4 shrink-0 transition-colors',
                          active ? 'text-blue-400' : 'text-slate-500 group-hover:text-slate-300',
                        )}
                      />
                      {(!collapsed || isMobile) && <span className="truncate">{item.label}</span>}
                    </span>

                    {item.id === 'approvals' &&
                    pendingApprovalsCount > 0 &&
                    (!collapsed || isMobile) ? (
                      <span className="rounded-full bg-amber-500/20 px-1.5 py-0.5 text-[10px] font-semibold text-amber-300 border border-amber-500/30">
                        {pendingApprovalsCount}
                      </span>
                    ) : null}
                  </Link>
                );
              })}
            </div>
          );
        })}
      </nav>

      {(!collapsed || isMobile) && (
        <div className="border-t border-slate-800/80 p-3">
          <div className="rounded-xl border border-blue-500/20 bg-blue-950/25 p-3">
            <p className="text-xs font-medium text-blue-200">Frontend Preview Mode</p>
            <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
              Interactive UI state active. Connect FastAPI &amp; Supabase for live persistence.
            </p>
          </div>
        </div>
      )}
    </div>
  );

  return (
    <>
      <aside
        className={cn(
          'hidden shrink-0 border-r border-slate-800/80 bg-[#070D1F] transition-all duration-200 lg:block',
          collapsed ? 'w-[72px]' : 'w-64',
        )}
      >
        {renderLinks(false)}
      </aside>

      {mobileOpen && (
        <div
          className="fixed inset-0 z-50 flex bg-slate-950/80 backdrop-blur-xs lg:hidden"
          onClick={onCloseMobile}
        >
          <aside
            className="h-full w-72 border-r border-slate-800 bg-[#070D1F]"
            onClick={(e) => e.stopPropagation()}
          >
            {renderLinks(true)}
          </aside>
        </div>
      )}
    </>
  );
}
