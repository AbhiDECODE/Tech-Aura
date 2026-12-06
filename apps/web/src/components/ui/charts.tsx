'use client';

import { useState } from 'react';

export interface MonthlyFinancialPoint {
  month: string;
  revenue: number;
  expenses: number;
}

export function RevenueExpenseAreaChart({ data }: { data: readonly MonthlyFinancialPoint[] }) {
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);
  const width = 640;
  const height = 220;
  const padX = 36;
  const padY = 24;

  const maxVal = Math.max(...data.flatMap((d) => [d.revenue, d.expenses]), 1) * 1.12;
  const stepX = data.length > 1 ? (width - padX * 2) / (data.length - 1) : 0;

  const toY = (val: number) => height - padY - (val / maxVal) * (height - padY * 2);
  const toX = (idx: number) => padX + idx * stepX;

  const revPoints = data.map((d, i) => `${toX(i)},${toY(d.revenue)}`).join(' ');
  const expPoints = data.map((d, i) => `${toX(i)},${toY(d.expenses)}`).join(' ');
  const revArea = `M ${toX(0)},${height - padY} L ${data.map((d, i) => `${toX(i)},${toY(d.revenue)}`).join(' L ')} L ${toX(data.length - 1)},${height - padY} Z`;

  const active = hoveredIdx !== null ? data[hoveredIdx] : data[data.length - 1];

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <div className="flex items-center gap-4">
          <span className="inline-flex items-center gap-1.5 text-slate-300">
            <span className="h-2.5 w-2.5 rounded-full bg-blue-500" />
            Revenue
          </span>
          <span className="inline-flex items-center gap-1.5 text-slate-300">
            <span className="h-2.5 w-2.5 rounded-full bg-violet-500" />
            Expenses
          </span>
        </div>
        {active ? (
          <div className="rounded-md border border-slate-800 bg-slate-900/80 px-2.5 py-1 text-slate-300">
            <span className="font-medium text-white">{active.month}:</span> Rev{' '}
            <span className="text-blue-400">${active.revenue}k</span> · Exp{' '}
            <span className="text-violet-400">${active.expenses}k</span>
          </div>
        ) : null}
      </div>

      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="h-56 w-full overflow-visible"
        role="img"
        aria-label="Revenue versus Expenses trend chart"
      >
        <defs>
          <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#3B82F6" stopOpacity="0.35" />
            <stop offset="100%" stopColor="#3B82F6" stopOpacity="0.0" />
          </linearGradient>
        </defs>

        {[0.25, 0.5, 0.75, 1].map((ratio) => {
          const y = height - padY - ratio * (height - padY * 2);
          return (
            <line
              key={ratio}
              x1={padX}
              x2={width - padX}
              y1={y}
              y2={y}
              stroke="rgba(148,163,184,0.12)"
              strokeDasharray="4 4"
            />
          );
        })}

        <path d={revArea} fill="url(#revGrad)" />
        <polyline fill="none" stroke="#3B82F6" strokeWidth="2.5" points={revPoints} />
        <polyline
          fill="none"
          stroke="#8B5CF6"
          strokeWidth="2"
          strokeDasharray="5 4"
          points={expPoints}
        />

        {data.map((point, idx) => (
          <g
            key={point.month}
            onMouseEnter={() => setHoveredIdx(idx)}
            onMouseLeave={() => setHoveredIdx(null)}
            className="cursor-pointer"
          >
            <circle
              cx={toX(idx)}
              cy={toY(point.revenue)}
              r={hoveredIdx === idx ? 5 : 3.5}
              fill="#3B82F6"
              stroke="#050A18"
              strokeWidth="1.5"
            />
            <circle
              cx={toX(idx)}
              cy={toY(point.expenses)}
              r={hoveredIdx === idx ? 4.5 : 3}
              fill="#8B5CF6"
              stroke="#050A18"
              strokeWidth="1.5"
            />
            <text x={toX(idx)} y={height - 4} textAnchor="middle" fill="#64748B" fontSize="11">
              {point.month}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}

export interface CategoryBarPoint {
  label: string;
  amount: number;
  budget: number;
  tone?: 'blue' | 'violet' | 'emerald' | 'amber';
}

const BAR_COLORS: Record<NonNullable<CategoryBarPoint['tone']>, string> = {
  blue: 'from-blue-500 to-cyan-400',
  violet: 'from-violet-500 to-indigo-400',
  emerald: 'from-emerald-500 to-teal-400',
  amber: 'from-amber-500 to-orange-400',
};

export function ExpenseBarChart({ data }: { data: readonly CategoryBarPoint[] }) {
  const maxBudget = Math.max(...data.map((d) => Math.max(d.amount, d.budget)), 1);

  return (
    <div className="space-y-3.5">
      {data.map((item) => {
        const pct = Math.min(100, Math.round((item.amount / maxBudget) * 100));
        const overBudget = item.amount > item.budget;
        const barGradient = overBudget ? BAR_COLORS.amber : BAR_COLORS[item.tone ?? 'blue'];

        return (
          <div key={item.label} className="space-y-1.5">
            <div className="flex items-center justify-between text-xs">
              <span className="font-medium text-slate-200">{item.label}</span>
              <span className="text-slate-400">
                <strong className={overBudget ? 'text-amber-300' : 'text-white'}>
                  ${item.amount}k
                </strong>{' '}
                / ${item.budget}k
              </span>
            </div>
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-900">
              <div
                className={`h-full rounded-full bg-gradient-to-r ${barGradient} transition-all duration-500`}
                style={{ width: `${pct}%` }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}
