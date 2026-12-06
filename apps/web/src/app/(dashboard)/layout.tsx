import type { ReactNode } from 'react';
import { OsShell } from '@/components/shell/os-shell';

export default function DashboardLayout({ children }: Readonly<{ children: ReactNode }>) {
  return <OsShell>{children}</OsShell>;
}
