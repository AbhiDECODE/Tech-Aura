import { getPublicEnv, isSupabaseConfigured } from '@/lib/env';
import { createSupabaseBrowserClient } from '@/lib/supabase/client';

export interface ApiHealthResponse {
  status: 'ok' | 'degraded';
  service: string;
  version: string;
}

export class ApiClientError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(message: string, status: number, code = 'api_error') {
    super(message);
    this.name = 'ApiClientError';
    this.status = status;
    this.code = code;
  }
}

const TOKEN_STORAGE_KEY = 'techaura_api_token';
const ORG_STORAGE_KEY = 'techaura_api_org_id';

export function getStoredApiCredentials(): { token: string; organizationId: string } {
  if (typeof window === 'undefined') {
    return { token: '', organizationId: '' };
  }
  return {
    token: window.localStorage.getItem(TOKEN_STORAGE_KEY) ?? '',
    organizationId: window.localStorage.getItem(ORG_STORAGE_KEY) ?? '',
  };
}

export function setStoredApiCredentials(token: string, organizationId: string): void {
  if (typeof window === 'undefined') return;
  if (token.trim()) {
    window.localStorage.setItem(TOKEN_STORAGE_KEY, token.trim());
  } else {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
  if (organizationId.trim()) {
    window.localStorage.setItem(ORG_STORAGE_KEY, organizationId.trim());
  } else {
    window.localStorage.removeItem(ORG_STORAGE_KEY);
  }
}

export function clearApiCredentials(): void {
  if (typeof window === 'undefined') return;
  window.localStorage.removeItem(TOKEN_STORAGE_KEY);
  window.localStorage.removeItem(ORG_STORAGE_KEY);
}

async function resolveAccessToken(explicitToken?: string): Promise<string> {
  if (explicitToken) return explicitToken;
  const stored = getStoredApiCredentials();
  if (stored.token) return stored.token;

  if (typeof window !== 'undefined' && isSupabaseConfigured()) {
    try {
      const supabase = createSupabaseBrowserClient();
      const { data } = await supabase.auth.getSession();
      if (data.session?.access_token) {
        return data.session.access_token;
      }
    } catch {
      // Ignore browser Supabase lookup failures and fall through without token.
    }
  }
  return '';
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit & { token?: string; organizationId?: string } = {},
): Promise<T> {
  const { NEXT_PUBLIC_API_URL } = getPublicEnv();
  const stored = getStoredApiCredentials();
  const token = await resolveAccessToken(options.token);
  const organizationId = options.organizationId ?? stored.organizationId;

  const headers = new Headers(options.headers);
  headers.set('Accept', 'application/json');
  if (options.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (organizationId) {
    headers.set('X-Organization-Id', organizationId);
  }

  const response = await fetch(`${NEXT_PUBLIC_API_URL}${path}`, {
    ...options,
    headers,
    cache: 'no-store',
  });

  if (response.status === 204) {
    return undefined as T;
  }

  const contentType = response.headers.get('content-type') ?? '';
  if (!response.ok) {
    let message = `API request failed (${response.status})`;
    let code = `http_${response.status}`;
    if (contentType.includes('application/json')) {
      const errBody = (await response.json()) as {
        error?: { code?: string; message?: string };
        detail?: string;
      };
      if (errBody.error?.message) {
        message = errBody.error.message;
        code = errBody.error.code ?? code;
      } else if (errBody.detail) {
        message = errBody.detail;
      }
    }
    throw new ApiClientError(message, response.status, code);
  }

  if (contentType.includes('text/csv')) {
    return (await response.text()) as T;
  }
  return (await response.json()) as T;
}

export async function fetchApiHealth(accessToken?: string): Promise<ApiHealthResponse> {
  return apiRequest<ApiHealthResponse>('/api/v1/health/live', {
    method: 'GET',
    token: accessToken,
  });
}
