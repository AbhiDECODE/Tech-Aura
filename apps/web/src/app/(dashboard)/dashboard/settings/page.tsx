'use client';

import { ROLE_PERMISSIONS } from '@techaura/config';
import type { WorkspaceRole } from '@techaura/types';
import { Settings, ShieldCheck } from 'lucide-react';
import { useState } from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input, Select } from '@/components/ui/input';
import { useAppState } from '@/context/app-state-context';

const TABS = ['Workspace', 'RBAC Matrix', 'AI & Security'] as const;
const ROLES: readonly WorkspaceRole[] = ['owner', 'admin', 'manager', 'member', 'viewer'];

export default function SettingsPage() {
  const { activeOrg, pushToast } = useAppState();
  const [activeTab, setActiveTab] = useState<(typeof TABS)[number]>('Workspace');
  const [displayName, setDisplayName] = useState(activeOrg.name);
  const [region, setRegion] = useState(activeOrg.region);
  const [defaultProvider, setDefaultProvider] = useState('mock');
  const [error, setError] = useState<string | null>(null);

  const saveSettings = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (displayName.trim().length < 2) {
      setError('Workspace display name must be at least 2 characters.');
      return;
    }
    pushToast('Workspace settings saved (UI state)', 'success');
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">Workspace Settings</h1>
        <p className="text-sm text-slate-400">
          Manage tenant profile, RBAC role permissions, and AI security policies.
        </p>
      </div>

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
              <Settings className="h-4 w-4 text-blue-400" /> General Configuration
            </CardTitle>
            <CardDescription>Tenant slug: {activeOrg.slug}</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={saveSettings} className="space-y-4">
              <div className="space-y-1.5">
                <label htmlFor="wsName" className="text-xs font-medium text-slate-300">
                  Organization Name
                </label>
                <Input
                  id="wsName"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                />
              </div>
              <div className="space-y-1.5">
                <label htmlFor="wsRegion" className="text-xs font-medium text-slate-300">
                  Data Residency Region
                </label>
                <Select id="wsRegion" value={region} onChange={(e) => setRegion(e.target.value)}>
                  <option value="US-East">US-East</option>
                  <option value="EU-Central">EU-Central</option>
                  <option value="AP-South">AP-South</option>
                </Select>
              </div>
              {error && (
                <p role="alert" className="text-xs text-rose-300">
                  {error}
                </p>
              )}
              <Button type="submit">Save Changes</Button>
            </form>
          </CardContent>
        </Card>
      )}

      {activeTab === 'RBAC Matrix' && (
        <Card>
          <CardHeader>
            <CardTitle>Canonical RBAC Permissions (@techaura/config)</CardTitle>
            <CardDescription>
              Enforced across API dependencies and frontend navigation
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {ROLES.map((role) => (
              <div
                key={role}
                className="flex flex-col justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/50 p-3.5 sm:flex-row sm:items-center"
              >
                <Badge variant="violet" className="w-fit uppercase">
                  {role}
                </Badge>
                <div className="flex flex-wrap gap-1.5">
                  {ROLE_PERMISSIONS[role].map((perm) => (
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

      {activeTab === 'AI & Security' && (
        <Card className="max-w-2xl">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-emerald-400" /> AI Gateway &amp; RLS Posture
            </CardTitle>
            <CardDescription>
              Provider keys remain server-side in `apps/api`; browser only controls routing
              preference.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-1.5">
              <label htmlFor="aiDefault" className="text-xs font-medium text-slate-300">
                Default Model Provider
              </label>
              <Select
                id="aiDefault"
                value={defaultProvider}
                onChange={(e) => setDefaultProvider(e.target.value)}
              >
                <option value="mock">Mock Deterministic Engine</option>
                <option value="openai">OpenAI</option>
                <option value="anthropic">Anthropic</option>
                <option value="gemini">Google Gemini</option>
              </Select>
            </div>
            <Button
              onClick={() => pushToast(`Default AI route updated to ${defaultProvider}`, 'info')}
            >
              Apply Routing Policy
            </Button>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
