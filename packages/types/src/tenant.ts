export type TenantPlan = 'starter' | 'growth' | 'enterprise';

export type TenantStatus = 'provisioning' | 'active' | 'suspended';

export interface Tenant {
  id: string;
  slug: string;
  name: string;
  plan: TenantPlan;
  status: TenantStatus;
  createdAt: string;
  updatedAt: string;
}

export interface TenantContext {
  tenantId: string;
  tenantSlug: string;
  userId: string;
  role: WorkspaceRole;
}

export type WorkspaceRole = 'owner' | 'admin' | 'manager' | 'member' | 'viewer';
