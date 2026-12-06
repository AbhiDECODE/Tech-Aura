import type { WorkspaceRole } from './tenant';

export type PermissionAction =
  | 'tenant:read'
  | 'tenant:manage'
  | 'billing:read'
  | 'billing:manage'
  | 'hr:read'
  | 'hr:manage'
  | 'crm:read'
  | 'crm:manage'
  | 'marketing:read'
  | 'marketing:manage'
  | 'projects:read'
  | 'projects:manage'
  | 'ai:invoke'
  | 'ai:configure';

export interface AuthenticatedSession {
  userId: string;
  email: string;
  activeTenantId: string | null;
  role: WorkspaceRole | null;
}
