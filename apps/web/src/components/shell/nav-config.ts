import type { LucideIcon } from 'lucide-react';
import {
  Activity,
  BarChart3,
  Bot,
  Briefcase,
  CheckSquare,
  Cpu,
  DollarSign,
  FileText,
  Headphones,
  LayoutDashboard,
  Megaphone,
  Plug,
  Settings,
  Users,
  Workflow,
} from 'lucide-react';

export interface NavItem {
  id: string;
  label: string;
  href: string;
  icon: LucideIcon;
  section: 'Core' | 'Business OS' | 'Intelligence' | 'Governance';
}

export const NAV_ITEMS: readonly NavItem[] = [
  {
    id: 'dashboard',
    label: 'Executive Dashboard',
    href: '/dashboard',
    icon: LayoutDashboard,
    section: 'Core',
  },
  {
    id: 'command-centre',
    label: 'AI Command Centre',
    href: '/dashboard/command-centre',
    icon: Cpu,
    section: 'Intelligence',
  },
  {
    id: 'agents',
    label: 'AI Agents',
    href: '/dashboard/agents',
    icon: Bot,
    section: 'Intelligence',
  },
  {
    id: 'analytics',
    label: 'Analytics',
    href: '/dashboard/analytics',
    icon: BarChart3,
    section: 'Intelligence',
  },
  {
    id: 'automation',
    label: 'Automation Studio',
    href: '/dashboard/automation',
    icon: Workflow,
    section: 'Intelligence',
  },
  {
    id: 'finance',
    label: 'Finance',
    href: '/dashboard/finance',
    icon: DollarSign,
    section: 'Business OS',
  },
  {
    id: 'hr',
    label: 'HR Management',
    href: '/dashboard/hr',
    icon: Users,
    section: 'Business OS',
  },
  {
    id: 'crm',
    label: 'CRM',
    href: '/dashboard/crm',
    icon: Briefcase,
    section: 'Business OS',
  },
  {
    id: 'marketing',
    label: 'Marketing',
    href: '/dashboard/marketing',
    icon: Megaphone,
    section: 'Business OS',
  },
  {
    id: 'operations',
    label: 'Operations',
    href: '/dashboard/operations',
    icon: Activity,
    section: 'Business OS',
  },
  {
    id: 'support',
    label: 'Customer Support',
    href: '/dashboard/support',
    icon: Headphones,
    section: 'Business OS',
  },
  {
    id: 'approvals',
    label: 'Approvals',
    href: '/dashboard/approvals',
    icon: CheckSquare,
    section: 'Governance',
  },
  {
    id: 'documents',
    label: 'Documents',
    href: '/dashboard/documents',
    icon: FileText,
    section: 'Governance',
  },
  {
    id: 'integrations',
    label: 'Integrations',
    href: '/dashboard/integrations',
    icon: Plug,
    section: 'Governance',
  },
  {
    id: 'settings',
    label: 'Settings',
    href: '/dashboard/settings',
    icon: Settings,
    section: 'Governance',
  },
] as const;

export const NAV_SECTIONS: readonly NavItem['section'][] = [
  'Core',
  'Intelligence',
  'Business OS',
  'Governance',
];
