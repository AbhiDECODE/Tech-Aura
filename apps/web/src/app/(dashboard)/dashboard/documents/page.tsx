'use client';

import { FileText, Plus, Shield } from 'lucide-react';
import { useState } from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { DataTable, type ColumnDef } from '@/components/ui/data-table';
import { Input, Select } from '@/components/ui/input';
import { Modal } from '@/components/ui/modal';
import { useAppState } from '@/context/app-state-context';
import { buildTenantStoragePath } from '@/lib/supabase/storage';

interface VaultDocument {
  id: string;
  name: string;
  folder: 'Finance' | 'Legal' | 'HR' | 'Operations';
  storageKey: string;
  sizeLabel: string;
  updatedAt: string;
}

const INITIAL_DOCS: VaultDocument[] = [
  {
    id: 'doc_1',
    name: 'Q4-Board-Financial-Pack.pdf',
    folder: 'Finance',
    storageKey: 'finance/Q4-Board-Financial-Pack.pdf',
    sizeLabel: '2.4 MB',
    updatedAt: 'Today',
  },
  {
    id: 'doc_2',
    name: 'SOC2-Type-II-Vendor-SOP.md',
    folder: 'Operations',
    storageKey: 'operations/SOC2-Type-II-Vendor-SOP.md',
    sizeLabel: '184 KB',
    updatedAt: 'Yesterday',
  },
  {
    id: 'doc_3',
    name: 'Enterprise-MSA-Template-2026.docx',
    folder: 'Legal',
    storageKey: 'legal/Enterprise-MSA-Template-2026.docx',
    sizeLabel: '640 KB',
    updatedAt: 'Dec 01',
  },
];

export default function DocumentManagementPage() {
  const { activeOrg, pushToast } = useAppState();
  const [docs, setDocs] = useState<VaultDocument[]>(INITIAL_DOCS);
  const [modalOpen, setModalOpen] = useState(false);
  const [fileName, setFileName] = useState('');
  const [folder, setFolder] = useState<VaultDocument['folder']>('Finance');
  const [error, setError] = useState<string | null>(null);

  const columns: ColumnDef<VaultDocument>[] = [
    { key: 'name', label: 'Document' },
    {
      key: 'folder',
      label: 'Folder',
      render: (r) => <Badge variant="secondary">{r.folder}</Badge>,
    },
    {
      key: 'storageKey',
      label: 'Tenant Storage Path',
      render: (r) => (
        <span className="font-mono text-xs text-blue-300">
          {buildTenantStoragePath(activeOrg.slug, r.storageKey)}
        </span>
      ),
    },
    { key: 'sizeLabel', label: 'Size', align: 'right' },
    { key: 'updatedAt', label: 'Updated' },
  ];

  const handleRegister = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    const clean = fileName.trim();
    if (clean.length < 3 || !clean.includes('.')) {
      setError('Enter a valid filename including extension (e.g. policy.pdf).');
      return;
    }
    setDocs((prev) => [
      {
        id: `doc_${Date.now()}`,
        name: clean,
        folder,
        storageKey: `${folder.toLowerCase()}/${clean}`,
        sizeLabel: '512 KB',
        updatedAt: 'Just now',
      },
      ...prev,
    ]);
    pushToast(`Registered ${clean} in tenant vault`, 'success');
    setFileName('');
    setModalOpen(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Document Management</h1>
          <p className="text-sm text-slate-400">
            Tenant-scoped asset vault prefixed by{' '}
            <code className="text-blue-300">tenant-assets/{activeOrg.slug}/</code>.
          </p>
        </div>
        <Button onClick={() => setModalOpen(true)}>
          <Plus className="h-4 w-4" /> Register Document
        </Button>
      </div>

      <div className="flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-xs text-emerald-200">
        <Shield className="h-4 w-4 shrink-0" />
        Storage paths are isolated per tenant using `buildTenantStoragePath()` and private
        signed-URL policies.
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <FileText className="h-4 w-4 text-blue-400" /> Workspace Vault
          </CardTitle>
        </CardHeader>
        <CardContent>
          <DataTable
            rows={docs}
            columns={columns}
            rowKey={(r) => r.id}
            searchPlaceholder="Search files or storage paths..."
            filterKey="folder"
            filterOptions={[
              { label: 'Finance', value: 'Finance' },
              { label: 'Operations', value: 'Operations' },
              { label: 'Legal', value: 'Legal' },
              { label: 'HR', value: 'HR' },
            ]}
          />
        </CardContent>
      </Card>

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Register Vault Document"
        description="Simulates tenant-scoped object registration before Supabase Storage signed upload."
      >
        <form onSubmit={handleRegister} className="space-y-4">
          <div className="space-y-1.5">
            <label htmlFor="docName" className="text-xs font-medium text-slate-300">
              File Name
            </label>
            <Input
              id="docName"
              value={fileName}
              onChange={(e) => setFileName(e.target.value)}
              placeholder="2027-Operating-Plan.pdf"
            />
          </div>
          <div className="space-y-1.5">
            <label htmlFor="docFolder" className="text-xs font-medium text-slate-300">
              Vault Folder
            </label>
            <Select
              id="docFolder"
              value={folder}
              onChange={(e) => setFolder(e.target.value as VaultDocument['folder'])}
            >
              <option value="Finance">Finance</option>
              <option value="Operations">Operations</option>
              <option value="Legal">Legal</option>
              <option value="HR">HR</option>
            </Select>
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
            <Button type="submit">Register</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
