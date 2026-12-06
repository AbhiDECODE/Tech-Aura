'use client';

import { useRouter } from 'next/navigation';
import { ArrowRight, Search } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import { NAV_ITEMS } from '@/components/shell/nav-config';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Modal } from '@/components/ui/modal';
import { useAppState } from '@/context/app-state-context';
import { apiRequest } from '@/lib/api-client';

interface SearchEntry {
  id: string;
  title: string;
  subtitle: string;
  category: string;
  href: string;
}

export function GlobalSearchModal() {
  const router = useRouter();
  const { searchOpen, setSearchOpen, orgContext } = useAppState();
  const [query, setQuery] = useState('');
  const [liveEntries, setLiveEntries] = useState<SearchEntry[]>([]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setSearchOpen(!searchOpen);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [searchOpen, setSearchOpen]);

  useEffect(() => {
    if (!searchOpen || !orgContext) {
      setLiveEntries([]);
      return;
    }
    let cancelled = false;
    const perms = new Set(orgContext.permissions);

    const loadRecords = async () => {
      const gathered: SearchEntry[] = [];
      try {
        if (perms.has('hr:read')) {
          const emps =
            await apiRequest<{ id: string; full_name: string; job_title: string }[]>(
              '/api/v1/hr/employees',
            );
          for (const e of emps.slice(0, 15)) {
            gathered.push({
              id: e.id,
              title: e.full_name,
              subtitle: e.job_title,
              category: 'Employee',
              href: '/dashboard/hr',
            });
          }
        }
        if (perms.has('crm:read')) {
          const deals =
            await apiRequest<{ id: string; account_name: string; title: string; stage: string }[]>(
              '/api/v1/crm/deals',
            );
          for (const d of deals.slice(0, 15)) {
            gathered.push({
              id: d.id,
              title: `${d.account_name} — ${d.title}`,
              subtitle: d.stage,
              category: 'Deal',
              href: '/dashboard/crm',
            });
          }
        }
        if (perms.has('finance:read')) {
          const invs = await apiRequest<{ id: string; invoice_number: string; status: string }[]>(
            '/api/v1/finance/invoices',
          );
          for (const i of invs.slice(0, 15)) {
            gathered.push({
              id: i.id,
              title: i.invoice_number,
              subtitle: i.status,
              category: 'Invoice',
              href: '/dashboard/finance',
            });
          }
        }
      } catch {
        // Ignore transient search fetch errors and fall back to module entries.
      }
      if (!cancelled) setLiveEntries(gathered);
    };

    void loadRecords();
    return () => {
      cancelled = true;
    };
  }, [searchOpen, orgContext]);

  const entries = useMemo<SearchEntry[]>(() => {
    const navEntries: SearchEntry[] = NAV_ITEMS.map((item) => ({
      id: `nav_${item.id}`,
      title: item.label,
      subtitle: item.section,
      category: 'Module',
      href: item.href,
    }));
    return [...navEntries, ...liveEntries];
  }, [liveEntries]);

  const results = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return entries.slice(0, 8);
    return entries
      .filter(
        (item) =>
          item.title.toLowerCase().includes(q) ||
          item.subtitle.toLowerCase().includes(q) ||
          item.category.toLowerCase().includes(q),
      )
      .slice(0, 10);
  }, [entries, query]);

  const navigate = (href: string) => {
    setSearchOpen(false);
    setQuery('');
    router.push(href);
  };

  return (
    <Modal
      open={searchOpen}
      onClose={() => setSearchOpen(false)}
      title="Global Command Search"
      description="Jump to any TECH AURA module or persisted workspace record."
      className="max-w-xl"
    >
      <div className="space-y-4">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
          <Input
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search modules, employees, deals, invoices..."
            className="pl-9"
          />
        </div>

        <div className="max-h-72 space-y-1.5 overflow-y-auto">
          {results.length === 0 ? (
            <p className="py-8 text-center text-sm text-slate-500">
              No records match &ldquo;{query}&rdquo;.
            </p>
          ) : (
            results.map((entry) => (
              <button
                key={entry.id}
                type="button"
                onClick={() => navigate(entry.href)}
                className="flex w-full items-center justify-between rounded-lg border border-slate-800/70 bg-slate-900/60 px-3 py-2.5 text-left transition hover:border-blue-500/40 hover:bg-slate-900"
              >
                <div>
                  <div className="text-sm font-medium text-white">{entry.title}</div>
                  <div className="text-xs text-slate-400">{entry.subtitle}</div>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant="secondary">{entry.category}</Badge>
                  <ArrowRight className="h-3.5 w-3.5 text-slate-500" />
                </div>
              </button>
            ))
          )}
        </div>
      </div>
    </Modal>
  );
}
