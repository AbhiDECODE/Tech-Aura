'use client';

import { ArrowDown, ArrowUp, ArrowUpDown, Inbox, Search } from 'lucide-react';
import { useMemo, useState, type ReactNode } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';

export interface ColumnDef<T> {
  key: keyof T & string;
  label: string;
  sortable?: boolean;
  align?: 'left' | 'right';
  render?: (row: T) => ReactNode;
  sortValue?: (row: T) => string | number;
}

interface DataTableProps<T> {
  rows: readonly T[];
  columns: readonly ColumnDef<T>[];
  rowKey: (row: T) => string;
  searchPlaceholder?: string;
  searchKeys?: readonly (keyof T & string)[];
  filterOptions?: readonly { label: string; value: string }[];
  filterKey?: keyof T & string;
  loading?: boolean;
  emptyTitle?: string;
  emptyDescription?: string;
  onRowClick?: (row: T) => void;
  toolbarExtra?: ReactNode;
}

export function DataTable<T>({
  rows,
  columns,
  rowKey,
  searchPlaceholder = 'Search records...',
  searchKeys,
  filterOptions,
  filterKey,
  loading = false,
  emptyTitle = 'No matching records',
  emptyDescription = 'Adjust your search query or active filter to view results.',
  onRowClick,
  toolbarExtra,
}: DataTableProps<T>) {
  const [query, setQuery] = useState('');
  const [activeFilter, setActiveFilter] = useState('all');
  const [sortKey, setSortKey] = useState<(keyof T & string) | null>(null);
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc');

  const filteredAndSorted = useMemo(() => {
    const q = query.trim().toLowerCase();
    const filtered = rows.filter((row) => {
      if (filterKey && activeFilter !== 'all') {
        const val = String(row[filterKey] ?? '').toLowerCase();
        if (val !== activeFilter.toLowerCase()) return false;
      }
      if (!q) return true;
      const keysToCheck = searchKeys ?? columns.map((c) => c.key);
      return keysToCheck.some((k) =>
        String(row[k] ?? '')
          .toLowerCase()
          .includes(q),
      );
    });

    if (!sortKey) return filtered;
    const colDef = columns.find((c) => c.key === sortKey);
    return [...filtered].sort((a, b) => {
      const aVal = colDef?.sortValue ? colDef.sortValue(a) : String(a[sortKey] ?? '');
      const bVal = colDef?.sortValue ? colDef.sortValue(b) : String(b[sortKey] ?? '');
      if (typeof aVal === 'number' && typeof bVal === 'number') {
        return sortDir === 'asc' ? aVal - bVal : bVal - aVal;
      }
      const cmp = String(aVal).localeCompare(String(bVal), undefined, { numeric: true });
      return sortDir === 'asc' ? cmp : -cmp;
    });
  }, [rows, query, activeFilter, filterKey, searchKeys, columns, sortKey, sortDir]);

  const toggleSort = (key: keyof T & string) => {
    if (sortKey === key) {
      setSortDir((prev) => (prev === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortKey(key);
      setSortDir('asc');
    }
  };

  return (
    <div className="space-y-3">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="relative w-full sm:max-w-xs">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
          <Input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={searchPlaceholder}
            aria-label={searchPlaceholder}
            className="pl-9"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {filterOptions && filterKey ? (
            <div className="flex flex-wrap items-center gap-1.5">
              <button
                type="button"
                onClick={() => setActiveFilter('all')}
                className={`rounded-md px-2.5 py-1 text-xs font-medium transition ${
                  activeFilter === 'all'
                    ? 'bg-blue-600/25 text-blue-300 border border-blue-500/40'
                    : 'bg-slate-900/70 text-slate-400 border border-slate-800 hover:text-slate-200'
                }`}
              >
                All
              </button>
              {filterOptions.map((opt) => (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => setActiveFilter(opt.value)}
                  className={`rounded-md px-2.5 py-1 text-xs font-medium transition ${
                    activeFilter === opt.value
                      ? 'bg-blue-600/25 text-blue-300 border border-blue-500/40'
                      : 'bg-slate-900/70 text-slate-400 border border-slate-800 hover:text-slate-200'
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          ) : null}
          {toolbarExtra}
        </div>
      </div>

      {loading ? (
        <div className="space-y-2 rounded-xl border border-slate-800/80 bg-slate-950/40 p-4">
          <Skeleton className="h-9 w-full" />
          <Skeleton className="h-11 w-full" />
          <Skeleton className="h-11 w-full" />
          <Skeleton className="h-11 w-full" />
        </div>
      ) : filteredAndSorted.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-800 bg-slate-950/30 px-6 py-12 text-center">
          <div className="mb-3 rounded-full bg-slate-900 p-3 text-slate-400">
            <Inbox className="h-5 w-5" />
          </div>
          <p className="font-display text-sm font-medium text-slate-200">{emptyTitle}</p>
          <p className="mt-1 max-w-sm text-xs text-slate-500">{emptyDescription}</p>
          {(query || activeFilter !== 'all') && (
            <Button
              variant="outline"
              size="sm"
              className="mt-4"
              onClick={() => {
                setQuery('');
                setActiveFilter('all');
              }}
            >
              Reset filters
            </Button>
          )}
        </div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-800/80 bg-slate-950/40">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-slate-800/80 bg-slate-900/60 text-xs uppercase tracking-wider text-slate-400">
                {columns.map((col) => (
                  <th
                    key={col.key}
                    className={`px-4 py-3 font-medium ${col.align === 'right' ? 'text-right' : ''}`}
                  >
                    {col.sortable !== false ? (
                      <button
                        type="button"
                        onClick={() => toggleSort(col.key)}
                        className="inline-flex items-center gap-1.5 hover:text-white"
                      >
                        <span>{col.label}</span>
                        {sortKey === col.key ? (
                          sortDir === 'asc' ? (
                            <ArrowUp className="h-3.5 w-3.5 text-blue-400" />
                          ) : (
                            <ArrowDown className="h-3.5 w-3.5 text-blue-400" />
                          )
                        ) : (
                          <ArrowUpDown className="h-3.5 w-3.5 opacity-40" />
                        )}
                      </button>
                    ) : (
                      col.label
                    )}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {filteredAndSorted.map((row) => (
                <tr
                  key={rowKey(row)}
                  onClick={onRowClick ? () => onRowClick(row) : undefined}
                  className={`transition-colors hover:bg-slate-900/60 ${
                    onRowClick ? 'cursor-pointer' : ''
                  }`}
                >
                  {columns.map((col) => (
                    <td
                      key={col.key}
                      className={`px-4 py-3 text-slate-200 ${col.align === 'right' ? 'text-right' : ''}`}
                    >
                      {col.render ? col.render(row) : String(row[col.key] ?? '')}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
