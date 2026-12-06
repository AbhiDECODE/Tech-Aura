'use client';

import { X } from 'lucide-react';
import { useAppState } from '@/context/app-state-context';

const TONE_BORDER = {
  info: 'border-blue-500/40 bg-slate-900/95 text-blue-200',
  success: 'border-emerald-500/40 bg-slate-900/95 text-emerald-200',
  warning: 'border-amber-500/40 bg-slate-900/95 text-amber-200',
  danger: 'border-rose-500/40 bg-slate-900/95 text-rose-200',
};

export function ToastViewport() {
  const { toasts, dismissToast } = useAppState();
  if (toasts.length === 0) return null;

  return (
    <div className="fixed bottom-4 right-4 z-50 flex max-w-sm flex-col gap-2" aria-live="polite">
      {toasts.map((t) => (
        <div
          key={t.id}
          className={`flex items-center justify-between gap-3 rounded-xl border px-3.5 py-2.5 text-xs font-medium shadow-xl backdrop-blur-md ${TONE_BORDER[t.tone]}`}
        >
          <span>{t.title}</span>
          <button
            type="button"
            onClick={() => dismissToast(t.id)}
            aria-label="Dismiss notification"
            className="opacity-70 hover:opacity-100"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      ))}
    </div>
  );
}
