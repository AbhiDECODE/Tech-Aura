import type { PermissionAction, WorkspaceRole } from '@techaura/types';

export const ROLE_PERMISSIONS: Record<WorkspaceRole, readonly PermissionAction[]> = {
  owner: [
    'tenant:read',
    'tenant:manage',
    'billing:read',
    'billing:manage',
    'hr:read',
    'hr:manage',
    'crm:read',
    'crm:manage',
    'marketing:read',
    'marketing:manage',
    'projects:read',
    'projects:manage',
    'ai:invoke',
    'ai:configure',
  ],
  admin: [
    'tenant:read',
    'tenant:manage',
    'billing:read',
    'hr:read',
    'hr:manage',
    'crm:read',
    'crm:manage',
    'marketing:read',
    'marketing:manage',
    'projects:read',
    'projects:manage',
    'ai:invoke',
    'ai:configure',
  ],
  manager: [
    'tenant:read',
    'hr:read',
    'crm:read',
    'crm:manage',
    'marketing:read',
    'marketing:manage',
    'projects:read',
    'projects:manage',
    'ai:invoke',
  ],
  member: [
    'tenant:read',
    'crm:read',
    'marketing:read',
    'projects:read',
    'projects:manage',
    'ai:invoke',
  ],
  viewer: ['tenant:read', 'crm:read', 'marketing:read', 'projects:read'],
};

export function hasPermission(role: WorkspaceRole, action: PermissionAction): boolean {
  return ROLE_PERMISSIONS[role].includes(action);
}
