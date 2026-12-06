export type BusinessModuleId =
  | 'dashboard'
  | 'command-centre'
  | 'ai-agents'
  | 'hr'
  | 'finance'
  | 'crm'
  | 'marketing'
  | 'operations'
  | 'support'
  | 'analytics'
  | 'automation'
  | 'integrations'
  | 'documents'
  | 'approvals'
  | 'settings';

export type ModuleCategory = 'core' | 'business' | 'intelligence' | 'governance';

export type ModuleMaturity = 'planned' | 'scaffolded' | 'beta' | 'ga';

export interface BusinessModuleDescriptor {
  id: BusinessModuleId;
  name: string;
  summary: string;
  category: ModuleCategory;
  routePrefix: string;
  apiPrefix: string;
  maturity: ModuleMaturity;
}
