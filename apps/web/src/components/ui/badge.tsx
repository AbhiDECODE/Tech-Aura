import * as React from 'react';
import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from '@/lib/utils';

const badgeVariants = cva(
  'inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium transition-colors',
  {
    variants: {
      variant: {
        default: 'border-blue-500/30 bg-blue-500/15 text-blue-300',
        violet: 'border-violet-500/30 bg-violet-500/15 text-violet-300',
        emerald: 'border-emerald-500/30 bg-emerald-500/15 text-emerald-300',
        amber: 'border-amber-500/30 bg-amber-500/15 text-amber-300',
        danger: 'border-rose-500/30 bg-rose-500/15 text-rose-300',
        secondary: 'border-slate-700 bg-slate-800/80 text-slate-300',
        outline: 'border-slate-700/80 text-slate-400',
      },
    },
    defaultVariants: {
      variant: 'default',
    },
  },
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLDivElement>, VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <div className={cn(badgeVariants({ variant }), className)} {...props} />;
}
