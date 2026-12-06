'use client';

import { FileText, Plus, Shield } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { ApiConnectionBar } from '@/components/modules/api-connection-bar';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { DataTable } from '@/components/ui/data-table';
import { Input, Select } from '@/components/ui/input';
import { Modal } from '@/components/ui/modal';
import { useAppState } from '@/context/app-state-context';
import { ApiClientError, apiRequest } from '@/lib/api-client';
import { isSupabaseConfigured } from '@/lib/env';
import { createSupabaseBrowserClient } from '@/lib/supabase/client';
import { TENANT_STORAGE_BUCKET, buildTenantStoragePath } from '@/lib/supabase/storage';

interface DocumentRow {
  id: string;
  organization_id: string;
  uploaded_by_user_id: string;
  department_id: string | null;
  file_name: string;
  storage_key: string;
  content_type: string;
  size_bytes: number;
  created_at: string;
}

interface DepartmentRow {
  id: string;
  name: string;
}

export default function DocumentManagementPage() {
  const { orgContext, pushToast } = useAppState();
  const [docs, setDocs] = useState<DocumentRow[]>([]);
  const [departments, setDepartments] = useState<DepartmentRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [fileName, setFileName] = useState('');
  const [folder, setFolder] = useState('general');
  const [departmentId, setDepartmentId] = useState('');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setApiError(null);
    try {
      const [d, depts] = await Promise.all([
        apiRequest<DocumentRow[]>('/api/v1/documents'),
        apiRequest<DepartmentRow[]>('/api/v1/departments'),
      ]);
      setDocs(d);
      setDepartments(depts);
    } catch (err) {
      setApiError(
        err instanceof ApiClientError ? `${err.code}: ${err.message}` : 'Backend API unreachable.',
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    const resolvedName = (selectedFile?.name ?? fileName).trim();
    if (resolvedName.length < 3 || !resolvedName.includes('.')) {
      setError('Enter a valid filename including extension (e.g. policy.pdf).');
      return;
    }

    setSubmitting(true);
    try {
      const objectPath = `${folder.replace(/[^a-zA-Z0-9_-]/g, '') || 'general'}/${resolvedName}`;

      if (selectedFile && isSupabaseConfigured() && orgContext) {
        const supabase = createSupabaseBrowserClient();
        const fullKey = buildTenantStoragePath(orgContext.organization_id, objectPath);
        const { error: uploadErr } = await supabase.storage
          .from(TENANT_STORAGE_BUCKET)
          .upload(fullKey, selectedFile, { upsert: true });
        if (uploadErr) {
          throw new Error(`Supabase upload failed: ${uploadErr.message}`);
        }
      }

      await apiRequest('/api/v1/documents', {
        method: 'POST',
        body: JSON.stringify({
          file_name: resolvedName,
          object_path: objectPath,
          content_type: selectedFile?.type || 'application/octet-stream',
          size_bytes: selectedFile?.size ?? 0,
          department_id: departmentId || null,
        }),
      });
      pushToast(`Registered ${resolvedName} in database`, 'success');
      setFileName('');
      setSelectedFile(null);
      setModalOpen(false);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Document registration failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Document Management</h1>
          <p className="text-sm text-slate-400">
            Organization-isolated document vault synced with{' '}
            <code className="text-blue-300">/api/v1/documents</code> and Supabase Storage.
          </p>
        </div>
        <Button onClick={() => setModalOpen(true)}>
          <Plus className="h-4 w-4" /> Register Document
        </Button>
      </div>

      <ApiConnectionBar error={apiError} onRefresh={() => void loadAll()} loading={loading} />

      <div className="flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-xs text-emerald-200">
        <Shield className="h-4 w-4 shrink-0" />
        Storage paths are prefixed on the server with{' '}
        <code>&lt;organization_id&gt;/&lt;object_path&gt;</code> and enforced via composite
        department FKs and PostgreSQL RLS.
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <FileText className="h-4 w-4 text-blue-400" /> Organization Vault ({docs.length})
          </CardTitle>
        </CardHeader>
        <CardContent>
          <DataTable
            rows={docs}
            rowKey={(r) => r.id}
            loading={loading}
            searchPlaceholder="Search files or storage keys..."
            columns={[
              { key: 'file_name', label: 'Document' },
              {
                key: 'storage_key',
                label: 'Storage Key',
                render: (r) => (
                  <span className="font-mono text-xs text-blue-300">{r.storage_key}</span>
                ),
              },
              { key: 'content_type', label: 'Content Type' },
              {
                key: 'size_bytes',
                label: 'Bytes',
                align: 'right',
                render: (r) => r.size_bytes.toLocaleString(),
              },
              { key: 'created_at', label: 'Created' },
            ]}
          />
        </CardContent>
      </Card>

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Register Vault Document"
        description="Uploads to Supabase Storage (when configured) and persists metadata in PostgreSQL."
      >
        <form onSubmit={handleRegister} className="space-y-4">
          <div className="space-y-1.5">
            <label htmlFor="docFile" className="text-xs font-medium text-slate-300">
              Select File (optional for metadata-only registration)
            </label>
            <Input
              id="docFile"
              type="file"
              onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
            />
          </div>
          <div className="space-y-1.5">
            <label htmlFor="docName" className="text-xs font-medium text-slate-300">
              File Name
            </label>
            <Input
              id="docName"
              value={selectedFile?.name ?? fileName}
              onChange={(e) => setFileName(e.target.value)}
              placeholder="2027-Operating-Plan.pdf"
            />
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <label htmlFor="docFolder" className="text-xs font-medium text-slate-300">
                Folder Prefix
              </label>
              <Select id="docFolder" value={folder} onChange={(e) => setFolder(e.target.value)}>
                <option value="general">general</option>
                <option value="finance">finance</option>
                <option value="operations">operations</option>
                <option value="legal">legal</option>
                <option value="hr">hr</option>
              </Select>
            </div>
            <div className="space-y-1.5">
              <label htmlFor="docDept" className="text-xs font-medium text-slate-300">
                Department (optional)
              </label>
              <Select
                id="docDept"
                value={departmentId}
                onChange={(e) => setDepartmentId(e.target.value)}
              >
                <option value="">Organization-wide</option>
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name}
                  </option>
                ))}
              </Select>
            </div>
          </div>
          {error && (
            <p role="alert" className="text-xs text-rose-300">
              {error}
            </p>
          )}
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={submitting}>
              {submitting ? 'Saving...' : 'Save Document'}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
