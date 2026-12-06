import type { ReactNode } from 'react';

export type StatusTone = 'neutral' | 'success' | 'warning' | 'info' | 'violet' | 'danger';

export interface StatusPillProps {
  tone?: StatusTone;
  children: ReactNode;
  className?: string;
}

const TONE_CLASSES: Record<StatusTone, string> = {
  neutral: 'bg-slate-800/80 text-slate-300 border-slate-700/80',
  success: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
  warning: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
  info: 'bg-blue-500/15 text-blue-300 border-blue-500/30',
  violet: 'bg-violet-500/15 text-violet-300 border-violet-500/30',
  danger: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
};

export function StatusPill({ tone = 'neutral', children, className = '' }: StatusPillProps) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium tracking-wide ${TONE_CLASSES[tone]} ${className}`.trim()}
    >
      {children}
    </span>
  );
}
