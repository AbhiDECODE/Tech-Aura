'use client';

import { Plus, Settings, ShieldCheck, Trash2, Users } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { ApiConnectionBar } from '@/components/modules/api-connection-bar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { DataTable } from '@/components/ui/data-table';
import { Input, Select } from '@/components/ui/input';
import { Modal } from '@/components/ui/modal';
import { useAppState } from '@/context/app-state-context';
import { ApiClientError, apiRequest } from '@/lib/api-client';

interface OrgDto {
  id: string;
  slug: string;
  name: string;
  plan: 'starter' | 'growth' | 'enterprise';
  region: 'us-east' | 'eu-central' | 'ap-south';
  status: string;
}

interface RoleDto {
  id: string;
  slug: string;
  name: string;
  description: string;
  is_system: boolean;
  permissions: string[];
}

interface PermissionDto {
  code: string;
  module: string;
  description: string;
}

interface MembershipDto {
  id: string;
  user_email: string;
  user_full_name: string;
  role_id: string;
  role_slug: string;
  role_name: string;
  department_id: string | null;
  department_name: string | null;
  status: string;
}

interface DepartmentDto {
  id: string;
  name: string;
}

interface AuditLogDto {
  id: string;
  action: string;
  resource_type: string;
  actor_user_id: string;
  created_at: string;
}

const TABS = ['Workspace', 'Members', 'Roles & RBAC', 'Audit & AI'] as const;

export default function SettingsPage() {
  const { refreshWorkspace, pushToast } = useAppState();
  const [activeTab, setActiveTab] = useState<(typeof TABS)[number]>('Workspace');
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);

  const [org, setOrg] = useState<OrgDto | null>(null);
  const [displayName, setDisplayName] = useState('');
  const [plan, setPlan] = useState<'starter' | 'growth' | 'enterprise'>('starter');
  const [region, setRegion] = useState<'us-east' | 'eu-central' | 'ap-south'>('us-east');

  const [memberships, setMemberships] = useState<MembershipDto[]>([]);
  const [roles, setRoles] = useState<RoleDto[]>([]);
  const [permissions, setPermissions] = useState<PermissionDto[]>([]);
  const [departments, setDepartments] = useState<DepartmentDto[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogDto[]>([]);
  const [providers, setProviders] = useState<string[]>([]);

  const [inviteOpen, setInviteOpen] = useState(false);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRoleId, setInviteRoleId] = useState('');
  const [inviteDeptId, setInviteDeptId] = useState('');
  const [modalError, setModalError] = useState<string | null>(null);

  const [roleModalOpen, setRoleModalOpen] = useState(false);
  const [newRoleSlug, setNewRoleSlug] = useState('');
  const [newRoleName, setNewRoleName] = useState('');
  const [newRolePerms, setNewRolePerms] = useState<string[]>(['organization:read']);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setApiError(null);
    try {
      const [currentOrg, roleRows, permRows, memberRows, deptRows, logRows, aiProvs] =
        await Promise.all([
          apiRequest<OrgDto>('/api/v1/organizations/current'),
          apiRequest<RoleDto[]>('/api/v1/roles').catch(() => []),
          apiRequest<PermissionDto[]>('/api/v1/permissions').catch(() => []),
          apiRequest<MembershipDto[]>('/api/v1/memberships').catch(() => []),
          apiRequest<DepartmentDto[]>('/api/v1/departments').catch(() => []),
          apiRequest<AuditLogDto[]>('/api/v1/audit-logs?limit=20').catch(() => []),
          apiRequest<{ providers: string[] }>('/api/v1/ai/providers').catch(() => ({
            providers: [],
          })),
        ]);
      setOrg(currentOrg);
      setDisplayName(currentOrg.name);
      setPlan(currentOrg.plan);
      setRegion(currentOrg.region);
      setRoles(roleRows);
      setPermissions(permRows);
      setMemberships(memberRows);
      setDepartments(deptRows);
      setAuditLogs(logRows);
      setProviders(aiProvs.providers);
      if (roleRows[0] && !inviteRoleId) {
        const emp = roleRows.find((r) => r.slug === 'employee') ?? roleRows[0];
        setInviteRoleId(emp.id);
      }
    } catch (err) {
      setApiError(
        err instanceof ApiClientError ? `${err.code}: ${err.message}` : 'Backend API unreachable.',
      );
    } finally {
      setLoading(false);
    }
  }, [inviteRoleId]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const saveWorkspace = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest('/api/v1/organizations/current', {
        method: 'PATCH',
        body: JSON.stringify({ name: displayName.trim(), plan, region }),
      });
      await refreshWorkspace();
      pushToast('Organization settings updated in PostgreSQL', 'success');
      await loadAll();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Update failed', 'danger');
    }
  };

  const inviteMember = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    try {
      await apiRequest('/api/v1/memberships', {
        method: 'POST',
        body: JSON.stringify({
          user_email: inviteEmail.trim(),
          role_id: inviteRoleId,
          department_id: inviteDeptId || null,
        }),
      });
      pushToast('Member added to organization', 'success');
      setInviteEmail('');
      setInviteOpen(false);
      await loadAll();
    } catch (err) {
      setModalError(err instanceof Error ? err.message : 'Failed to add member');
    }
  };

  const removeMember = async (membershipId: string) => {
    try {
      await apiRequest(`/api/v1/memberships/${membershipId}`, { method: 'DELETE' });
      pushToast('Membership removed', 'info');
      await loadAll();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Removal failed', 'danger');
    }
  };

  const createRole = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    try {
      await apiRequest('/api/v1/roles', {
        method: 'POST',
        body: JSON.stringify({
          slug: newRoleSlug.trim(),
          name: newRoleName.trim(),
          permission_codes: newRolePerms,
        }),
      });
      pushToast('Custom role created', 'success');
      setNewRoleSlug('');
      setNewRoleName('');
      setRoleModalOpen(false);
      await loadAll();
    } catch (err) {
      setModalError(err instanceof Error ? err.message : 'Role creation failed');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">Workspace Settings</h1>
        <p className="text-sm text-slate-400">
          Manage organization profile, memberships, RBAC permissions, and audit telemetry.
        </p>
      </div>

      <ApiConnectionBar error={apiError} onRefresh={() => void loadAll()} loading={loading} />

      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        {TABS.map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setActiveTab(tab)}
            className={`rounded-lg px-3.5 py-1.5 text-xs font-medium transition ${
              activeTab === tab
                ? 'bg-blue-600/25 text-blue-200 border border-blue-500/40'
                : 'text-slate-400 hover:bg-slate-900 hover:text-white'
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      {activeTab === 'Workspace' && (
        <Card className="max-w-2xl">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Settings className="h-4 w-4 text-blue-400" /> Organization Profile
            </CardTitle>
            <CardDescription>Slug: {org?.slug ?? '—'}</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={saveWorkspace} className="space-y-4">
              <div className="space-y-1.5">
                <label htmlFor="wsName" className="text-xs font-medium text-slate-300">
                  Organization Name
                </label>
                <Input
                  id="wsName"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  required
                />
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <label htmlFor="wsPlan" className="text-xs font-medium text-slate-300">
                    Plan
                  </label>
                  <Select
                    id="wsPlan"
                    value={plan}
                    onChange={(e) => setPlan(e.target.value as 'starter' | 'growth' | 'enterprise')}
                  >
                    <option value="starter">Starter</option>
                    <option value="growth">Growth</option>
                    <option value="enterprise">Enterprise</option>
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <label htmlFor="wsRegion" className="text-xs font-medium text-slate-300">
                    Region
                  </label>
                  <Select
                    id="wsRegion"
                    value={region}
                    onChange={(e) =>
                      setRegion(e.target.value as 'us-east' | 'eu-central' | 'ap-south')
                    }
                  >
                    <option value="us-east">US-East</option>
                    <option value="eu-central">EU-Central</option>
                    <option value="ap-south">AP-South</option>
                  </Select>
                </div>
              </div>
              <Button type="submit" disabled={!org}>
                Save Changes
              </Button>
            </form>
          </CardContent>
        </Card>
      )}

      {activeTab === 'Members' && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <Users className="h-4 w-4 text-blue-400" /> Organization Memberships (
              {memberships.length})
            </CardTitle>
            <Button size="sm" onClick={() => setInviteOpen(true)}>
              <Plus className="h-3.5 w-3.5" /> Add Member
            </Button>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={memberships}
              rowKey={(r) => r.id}
              loading={loading}
              columns={[
                { key: 'user_email', label: 'Email' },
                { key: 'role_name', label: 'Role' },
                {
                  key: 'department_name',
                  label: 'Department',
                  render: (r) => r.department_name ?? '—',
                },
                { key: 'status', label: 'Status' },
                {
                  key: 'id',
                  label: 'Actions',
                  sortable: false,
                  render: (r) => (
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => void removeMember(r.id)}
                      aria-label={`Remove ${r.user_email}`}
                    >
                      <Trash2 className="h-3.5 w-3.5 text-rose-400" />
                    </Button>
                  ),
                },
              ]}
            />
          </CardContent>
        </Card>
      )}

      {activeTab === 'Roles & RBAC' && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Organization Roles ({roles.length})</CardTitle>
              <CardDescription>Server-enforced RBAC matrix from `/api/v1/roles`</CardDescription>
            </div>
            <Button size="sm" onClick={() => setRoleModalOpen(true)}>
              <Plus className="h-3.5 w-3.5" /> Custom Role
            </Button>
          </CardHeader>
          <CardContent className="space-y-3">
            {roles.map((role) => (
              <div
                key={role.id}
                className="flex flex-col justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/50 p-3.5 sm:flex-row sm:items-center"
              >
                <div>
                  <Badge variant="violet" className="uppercase">
                    {role.slug}
                  </Badge>
                  <p className="mt-1 text-xs text-slate-400">{role.description}</p>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {role.permissions.map((perm) => (
                    <span
                      key={perm}
                      className="rounded border border-slate-800 bg-slate-900 px-2 py-0.5 font-mono text-[11px] text-slate-300"
                    >
                      {perm}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {activeTab === 'Audit & AI' && (
        <div className="grid gap-6 lg:grid-cols-12">
          <Card className="lg:col-span-4">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <ShieldCheck className="h-4 w-4 text-emerald-400" /> Registered AI Providers
              </CardTitle>
            </CardHeader>
            <CardContent className="flex flex-wrap gap-2">
              {providers.length === 0 ? (
                <p className="text-xs text-slate-500">Authenticate to inspect providers.</p>
              ) : (
                providers.map((p) => (
                  <Badge key={p} variant="violet">
                    {p}
                  </Badge>
                ))
              )}
            </CardContent>
          </Card>

          <Card className="lg:col-span-8">
            <CardHeader>
              <CardTitle>Audit Logs ({auditLogs.length})</CardTitle>
            </CardHeader>
            <CardContent>
              <DataTable
                rows={auditLogs}
                rowKey={(r) => r.id}
                loading={loading}
                columns={[
                  { key: 'action', label: 'Action' },
                  { key: 'resource_type', label: 'Resource' },
                  { key: 'created_at', label: 'Timestamp' },
                ]}
              />
            </CardContent>
          </Card>
        </div>
      )}

      <Modal open={inviteOpen} onClose={() => setInviteOpen(false)} title="Add Organization Member">
        <form onSubmit={inviteMember} className="space-y-3">
          <Input
            type="email"
            value={inviteEmail}
            onChange={(e) => setInviteEmail(e.target.value)}
            placeholder="Synced user email"
            required
          />
          <Select value={inviteRoleId} onChange={(e) => setInviteRoleId(e.target.value)} required>
            {roles.map((r) => (
              <option key={r.id} value={r.id}>
                {r.name} ({r.slug})
              </option>
            ))}
          </Select>
          <Select value={inviteDeptId} onChange={(e) => setInviteDeptId(e.target.value)}>
            <option value="">No department</option>
            {departments.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name}
              </option>
            ))}
          </Select>
          {modalError && <p className="text-xs text-rose-300">{modalError}</p>}
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setInviteOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Add Member</Button>
          </div>
        </form>
      </Modal>

      <Modal
        open={roleModalOpen}
        onClose={() => setRoleModalOpen(false)}
        title="Create Custom Role"
      >
        <form onSubmit={createRole} className="space-y-3">
          <Input
            value={newRoleSlug}
            onChange={(e) => setNewRoleSlug(e.target.value)}
            placeholder="slug (e.g. auditor)"
            required
          />
          <Input
            value={newRoleName}
            onChange={(e) => setNewRoleName(e.target.value)}
            placeholder="Display name"
            required
          />
          <div className="max-h-40 space-y-1 overflow-y-auto rounded border border-slate-800 p-2 text-xs">
            {permissions.map((p) => (
              <label key={p.code} className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={newRolePerms.includes(p.code)}
                  onChange={() =>
                    setNewRolePerms((prev) =>
                      prev.includes(p.code) ? prev.filter((x) => x !== p.code) : [...prev, p.code],
                    )
                  }
                />
                <span className="font-mono">{p.code}</span>
              </label>
            ))}
          </div>
          {modalError && <p className="text-xs text-rose-300">{modalError}</p>}
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setRoleModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Create Role</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
