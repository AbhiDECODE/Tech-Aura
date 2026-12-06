import type { SupabaseClient } from '@supabase/supabase-js';

export const TENANT_STORAGE_BUCKET = 'tenant-assets';

/**
 * Enforces `<tenantId>/<objectPath>` key prefixing so Supabase Storage RLS
 * policies can cleanly isolate objects per tenant.
 */
export function buildTenantStoragePath(tenantId: string, objectPath: string): string {
  const cleanTenant = tenantId.replace(/[^a-zA-Z0-9_-]/g, '');
  const cleanObject = objectPath.replace(/^\/+/, '');
  if (!cleanTenant || !cleanObject) {
    throw new Error('Both tenantId and objectPath are required for tenant-scoped storage.');
  }
  return `${cleanTenant}/${cleanObject}`;
}

export async function createSignedTenantFileUrl(
  supabase: SupabaseClient,
  tenantId: string,
  objectPath: string,
  expiresInSeconds = 300,
): Promise<string> {
  const fullPath = buildTenantStoragePath(tenantId, objectPath);
  const { data, error } = await supabase.storage
    .from(TENANT_STORAGE_BUCKET)
    .createSignedUrl(fullPath, expiresInSeconds);

  if (error || !data?.signedUrl) {
    throw new Error(`Failed to generate signed URL: ${error?.message ?? 'unknown error'}`);
  }
  return data.signedUrl;
}
