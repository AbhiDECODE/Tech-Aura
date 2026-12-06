import * as React from 'react';
import { Slot } from '@radix-ui/react-slot';
import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from '@/lib/utils';

const buttonVariants = cva(
  'inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-lg text-sm font-medium transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500/80 disabled:pointer-events-none disabled:opacity-50 active:scale-[0.99] cursor-pointer',
  {
    variants: {
      variant: {
        default:
          'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-950/50 hover:from-blue-500 hover:to-blue-400 border border-blue-400/30',
        violet:
          'bg-gradient-to-r from-violet-600 to-indigo-600 text-white shadow-md shadow-violet-950/50 hover:from-violet-500 hover:to-indigo-500 border border-violet-400/30',
        outline:
          'border border-slate-700/80 bg-slate-900/70 text-slate-200 hover:bg-slate-800/80 hover:border-slate-600',
        ghost: 'text-slate-300 hover:bg-slate-800/70 hover:text-white',
        emerald: 'bg-emerald-600/90 text-white hover:bg-emerald-500 border border-emerald-400/30',
        danger: 'bg-rose-600/90 text-white hover:bg-rose-500 border border-rose-400/30',
      },
      size: {
        default: 'h-9 px-4 py-2',
        sm: 'h-8 rounded-md px-3 text-xs',
        lg: 'h-11 rounded-lg px-6 text-sm',
        icon: 'h-9 w-9 p-0',
      },
    },
    defaultVariants: {
      variant: 'default',
      size: 'default',
    },
  },
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>, VariantProps<typeof buttonVariants> {
  asChild?: boolean;
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, ...props }, ref) => {
    const Comp = asChild ? Slot : 'button';
    return (
      <Comp className={cn(buttonVariants({ variant, size, className }))} ref={ref} {...props} />
    );
  },
);
Button.displayName = 'Button';
