import '@fontsource-variable/inter';
import '@fontsource-variable/space-grotesk';
import type { Metadata } from 'next';
import type { ReactNode } from 'react';
import { AppStateProvider } from '@/context/app-state-context';
import './globals.css';

export const metadata: Metadata = {
  title: 'TECH AURA — AI Business Operating System',
  description:
    'Enterprise multi-tenant AI Business Operating System connecting operations, finance, HR, CRM, marketing, support, governance, and AI agents.',
};

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-[#050A18] text-slate-100 antialiased selection:bg-blue-500/30 selection:text-blue-100">
        <AppStateProvider>{children}</AppStateProvider>
      </body>
    </html>
  );
}
