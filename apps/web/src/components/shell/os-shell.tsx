'use client';

import { useState, type ReactNode } from 'react';
import { AiCeoDrawer } from '@/components/shell/ai-ceo-drawer';
import { GlobalSearchModal } from '@/components/shell/global-search-modal';
import { Sidebar } from '@/components/shell/sidebar';
import { ToastViewport } from '@/components/shell/toast-viewport';
import { Topbar } from '@/components/shell/topbar';

export function OsShell({ children }: { children: ReactNode }) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="flex min-h-screen overflow-x-hidden bg-[#050A18] text-slate-100">
      <Sidebar
        collapsed={collapsed}
        onToggleCollapse={() => setCollapsed((v) => !v)}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar onOpenMobileNav={() => setMobileOpen(true)} />
        <main className="aura-grid-bg flex-1 p-4 sm:p-6 lg:p-8">
          <div className="mx-auto max-w-7xl">{children}</div>
        </main>
      </div>

      <GlobalSearchModal />
      <AiCeoDrawer />
      <ToastViewport />
    </div>
  );
}
