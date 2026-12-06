'use client';

import {
  Briefcase,
  Building2,
  CalendarCheck,
  DollarSign,
  FileText,
  Plus,
  Star,
  UserPlus,
  Users,
} from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { ApiConnectionBar } from '@/components/modules/api-connection-bar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { DataTable, type ColumnDef } from '@/components/ui/data-table';
import { Input, Select, Textarea } from '@/components/ui/input';
import { Modal } from '@/components/ui/modal';
import { useAppState } from '@/context/app-state-context';
import { ApiClientError, apiRequest } from '@/lib/api-client';

interface DepartmentRow {
  id: string;
  code: string;
  name: string;
  description: string;
}

interface EmployeeRow {
  id: string;
  employee_code: string;
  full_name: string;
  email: string;
  job_title: string;
  department_id: string | null;
  status: string;
  location: string;
}

interface OpeningRow {
  id: string;
  title: string;
  headcount_target: number;
  status: string;
}

interface CandidateRow {
  id: string;
  opening_id: string;
  full_name: string;
  email: string;
  stage: string;
}

interface AttendanceRow {
  id: string;
  employee_id: string;
  work_date: string;
  status: string;
  hours_worked: number;
}

interface LeaveRow {
  id: string;
  employee_id: string;
  leave_type: string;
  start_date: string;
  end_date: string;
  status: string;
}

interface PayrollRow {
  id: string;
  employee_id: string;
  pay_period: string;
  gross_amount: number;
  deductions: number;
  net_amount: number;
  status: string;
}

interface EmpDocRow {
  id: string;
  employee_id: string;
  doc_type: string;
  file_name: string;
  storage_key: string;
}

interface PerfRow {
  id: string;
  employee_id: string;
  review_cycle: string;
  rating: number;
  summary: string;
}

const TABS = [
  'Directory',
  'Departments',
  'Recruitment',
  'Attendance',
  'Leave',
  'Payroll',
  'Documents',
  'Performance',
] as const;

export default function HrManagementPage() {
  const { pushToast } = useAppState();
  const [activeTab, setActiveTab] = useState<(typeof TABS)[number]>('Directory');
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);

  const [departments, setDepartments] = useState<DepartmentRow[]>([]);
  const [employees, setEmployees] = useState<EmployeeRow[]>([]);
  const [openings, setOpenings] = useState<OpeningRow[]>([]);
  const [candidates, setCandidates] = useState<CandidateRow[]>([]);
  const [attendance, setAttendance] = useState<AttendanceRow[]>([]);
  const [leaves, setLeaves] = useState<LeaveRow[]>([]);
  const [payroll, setPayroll] = useState<PayrollRow[]>([]);
  const [empDocs, setEmpDocs] = useState<EmpDocRow[]>([]);
  const [reviews, setReviews] = useState<PerfRow[]>([]);

  const [modalKind, setModalKind] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  // Employee form
  const [empCode, setEmpCode] = useState('');
  const [empName, setEmpName] = useState('');
  const [empEmail, setEmpEmail] = useState('');
  const [empTitle, setEmpTitle] = useState('');
  const [empDeptId, setEmpDeptId] = useState('');
  const [empLocation, setEmpLocation] = useState('Remote');

  // Department form
  const [deptCode, setDeptCode] = useState('');
  const [deptName, setDeptName] = useState('');

  // Opening / Candidate / Leave / Payroll / Attendance / Doc / Review forms
  const [openingTitle, setOpeningTitle] = useState('');
  const [candOpeningId, setCandOpeningId] = useState('');
  const [candName, setCandName] = useState('');
  const [candEmail, setCandEmail] = useState('');
  const [selectedEmpId, setSelectedEmpId] = useState('');
  const [workDate, setWorkDate] = useState('2026-12-06');
  const [leaveType, setLeaveType] = useState('annual');
  const [leaveStart, setLeaveStart] = useState('2026-12-20');
  const [leaveEnd, setLeaveEnd] = useState('2026-12-22');
  const [payPeriod, setPayPeriod] = useState('2026-12');
  const [grossAmount, setGrossAmount] = useState('10000');
  const [deductions, setDeductions] = useState('2000');
  const [docName, setDocName] = useState('');
  const [perfCycle, setPerfCycle] = useState('2026-Q4');
  const [perfRating, setPerfRating] = useState('5');
  const [perfSummary, setPerfSummary] = useState('');

  const loadAll = useCallback(async () => {
    setLoading(true);
    setApiError(null);
    try {
      const [depts, emps, ops, cands, att, lvs, pays, docs, perfs] = await Promise.all([
        apiRequest<DepartmentRow[]>('/api/v1/departments'),
        apiRequest<EmployeeRow[]>('/api/v1/hr/employees'),
        apiRequest<OpeningRow[]>('/api/v1/hr/openings'),
        apiRequest<CandidateRow[]>('/api/v1/hr/candidates'),
        apiRequest<AttendanceRow[]>('/api/v1/hr/attendance'),
        apiRequest<LeaveRow[]>('/api/v1/hr/leave-requests'),
        apiRequest<PayrollRow[]>('/api/v1/hr/payroll'),
        apiRequest<EmpDocRow[]>('/api/v1/hr/documents'),
        apiRequest<PerfRow[]>('/api/v1/hr/performance'),
      ]);
      setDepartments(depts);
      setEmployees(emps);
      setOpenings(ops);
      setCandidates(cands);
      setAttendance(att);
      setLeaves(lvs);
      setPayroll(pays);
      setEmpDocs(docs);
      setReviews(perfs);
      if (emps[0] && !selectedEmpId) setSelectedEmpId(emps[0].id);
      if (ops[0] && !candOpeningId) setCandOpeningId(ops[0].id);
    } catch (err) {
      setApiError(
        err instanceof ApiClientError ? `${err.code}: ${err.message}` : 'Backend API unreachable.',
      );
    } finally {
      setLoading(false);
    }
  }, [candOpeningId, selectedEmpId]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const submitForm = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    try {
      if (modalKind === 'employee') {
        await apiRequest('/api/v1/hr/employees', {
          method: 'POST',
          body: JSON.stringify({
            employee_code: empCode,
            full_name: empName,
            email: empEmail,
            job_title: empTitle,
            department_id: empDeptId || null,
            location: empLocation,
          }),
        });
        setEmpCode('');
        setEmpName('');
        setEmpEmail('');
        setEmpTitle('');
      } else if (modalKind === 'department') {
        await apiRequest('/api/v1/departments', {
          method: 'POST',
          body: JSON.stringify({ code: deptCode, name: deptName }),
        });
        setDeptCode('');
        setDeptName('');
      } else if (modalKind === 'opening') {
        await apiRequest('/api/v1/hr/openings', {
          method: 'POST',
          body: JSON.stringify({ title: openingTitle, department_id: empDeptId || null }),
        });
        setOpeningTitle('');
      } else if (modalKind === 'candidate') {
        await apiRequest('/api/v1/hr/candidates', {
          method: 'POST',
          body: JSON.stringify({
            opening_id: candOpeningId,
            full_name: candName,
            email: candEmail,
          }),
        });
        setCandName('');
        setCandEmail('');
      } else if (modalKind === 'attendance') {
        await apiRequest('/api/v1/hr/attendance', {
          method: 'POST',
          body: JSON.stringify({
            employee_id: selectedEmpId,
            work_date: workDate,
            status: 'present',
            hours_worked: 8,
          }),
        });
      } else if (modalKind === 'leave') {
        await apiRequest('/api/v1/hr/leave-requests', {
          method: 'POST',
          body: JSON.stringify({
            employee_id: selectedEmpId,
            leave_type: leaveType,
            start_date: leaveStart,
            end_date: leaveEnd,
          }),
        });
      } else if (modalKind === 'payroll') {
        await apiRequest('/api/v1/hr/payroll', {
          method: 'POST',
          body: JSON.stringify({
            employee_id: selectedEmpId,
            pay_period: payPeriod,
            gross_amount: Number(grossAmount),
            deductions: Number(deductions),
          }),
        });
      } else if (modalKind === 'document') {
        await apiRequest('/api/v1/hr/documents', {
          method: 'POST',
          body: JSON.stringify({
            employee_id: selectedEmpId,
            doc_type: 'contract',
            file_name: docName,
            object_path: docName,
          }),
        });
        setDocName('');
      } else if (modalKind === 'performance') {
        await apiRequest('/api/v1/hr/performance', {
          method: 'POST',
          body: JSON.stringify({
            employee_id: selectedEmpId,
            review_cycle: perfCycle,
            rating: Number(perfRating),
            summary: perfSummary,
          }),
        });
        setPerfSummary('');
      }
      pushToast('HR record persisted to database', 'success');
      setModalKind(null);
      await loadAll();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Request failed');
    }
  };

  const decideLeave = async (id: string, status: 'approved' | 'rejected') => {
    try {
      await apiRequest(`/api/v1/hr/leave-requests/${id}/decision`, {
        method: 'PATCH',
        body: JSON.stringify({ status }),
      });
      pushToast(`Leave request ${status}`, 'success');
      await loadAll();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Decision failed', 'danger');
    }
  };

  const empColumns: ColumnDef<EmployeeRow>[] = [
    { key: 'employee_code', label: 'Code' },
    {
      key: 'full_name',
      label: 'Employee',
      render: (r) => (
        <div>
          <div className="font-medium text-white">{r.full_name}</div>
          <div className="text-xs text-slate-400">{r.email}</div>
        </div>
      ),
    },
    { key: 'job_title', label: 'Title' },
    { key: 'location', label: 'Location' },
    {
      key: 'status',
      label: 'Status',
      render: (r) => (
        <Badge variant={r.status === 'active' ? 'emerald' : 'amber'}>{r.status}</Badge>
      ),
    },
  ];

  const deptColumns: ColumnDef<DepartmentRow>[] = [
    { key: 'code', label: 'Code' },
    { key: 'name', label: 'Department Name' },
    { key: 'description', label: 'Description' },
  ];

  const leaveColumns: ColumnDef<LeaveRow>[] = [
    { key: 'employee_id', label: 'Employee ID' },
    { key: 'leave_type', label: 'Type' },
    { key: 'start_date', label: 'Start' },
    { key: 'end_date', label: 'End' },
    {
      key: 'status',
      label: 'Status',
      render: (r) => (
        <div className="flex items-center gap-2">
          <Badge
            variant={
              r.status === 'approved' ? 'emerald' : r.status === 'rejected' ? 'danger' : 'amber'
            }
          >
            {r.status}
          </Badge>
          {r.status === 'pending' && (
            <>
              <Button
                size="sm"
                variant="emerald"
                onClick={() => void decideLeave(r.id, 'approved')}
              >
                Approve
              </Button>
              <Button
                size="sm"
                variant="outline"
                onClick={() => void decideLeave(r.id, 'rejected')}
              >
                Reject
              </Button>
            </>
          )}
        </div>
      ),
    },
  ];

  const payrollColumns: ColumnDef<PayrollRow>[] = [
    { key: 'employee_id', label: 'Employee ID' },
    { key: 'pay_period', label: 'Period' },
    {
      key: 'gross_amount',
      label: 'Gross',
      align: 'right',
      render: (r) => `$${r.gross_amount.toLocaleString()}`,
    },
    {
      key: 'net_amount',
      label: 'Net',
      align: 'right',
      render: (r) => `$${r.net_amount.toLocaleString()}`,
    },
    { key: 'status', label: 'Status' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">HR Management</h1>
          <p className="text-sm text-slate-400">
            Directory, departments, recruitment, attendance, leave, payroll, documents &amp;
            reviews.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button size="sm" onClick={() => setModalKind('employee')}>
            <UserPlus className="h-4 w-4" /> Employee
          </Button>
          <Button size="sm" variant="outline" onClick={() => setModalKind('department')}>
            <Building2 className="h-4 w-4" /> Department
          </Button>
        </div>
      </div>

      <ApiConnectionBar error={apiError} onRefresh={() => void loadAll()} loading={loading} />

      <div className="grid gap-4 sm:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Employees</CardDescription>
            <CardTitle className="text-2xl text-white">{employees.length}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Departments</CardDescription>
            <CardTitle className="text-2xl text-blue-400">{departments.length}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Open Roles</CardDescription>
            <CardTitle className="text-2xl text-violet-400">{openings.length}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Pending Leave</CardDescription>
            <CardTitle className="text-2xl text-amber-300">
              {leaves.filter((l) => l.status === 'pending').length}
            </CardTitle>
          </CardHeader>
        </Card>
      </div>

      <div className="flex flex-wrap gap-1.5 border-b border-slate-800 pb-3">
        {TABS.map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setActiveTab(tab)}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
              activeTab === tab
                ? 'bg-blue-600/25 text-blue-200 border border-blue-500/40'
                : 'text-slate-400 hover:bg-slate-900 hover:text-white'
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      {activeTab === 'Directory' && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <Users className="h-4 w-4 text-blue-400" /> Employee Directory
            </CardTitle>
            <Button size="sm" onClick={() => setModalKind('employee')}>
              <Plus className="h-3.5 w-3.5" /> Add Employee
            </Button>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={employees}
              columns={empColumns}
              rowKey={(r) => r.id}
              loading={loading}
              emptyTitle="No employees persisted yet"
            />
          </CardContent>
        </Card>
      )}

      {activeTab === 'Departments' && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <Building2 className="h-4 w-4 text-blue-400" /> Departments
            </CardTitle>
            <Button size="sm" onClick={() => setModalKind('department')}>
              <Plus className="h-3.5 w-3.5" /> Create Department
            </Button>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={departments}
              columns={deptColumns}
              rowKey={(r) => r.id}
              loading={loading}
            />
          </CardContent>
        </Card>
      )}

      {activeTab === 'Recruitment' && (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="flex items-center gap-2">
                <Briefcase className="h-4 w-4 text-violet-400" /> Job Openings ({openings.length})
              </CardTitle>
              <Button size="sm" onClick={() => setModalKind('opening')}>
                <Plus className="h-3.5 w-3.5" /> Opening
              </Button>
            </CardHeader>
            <CardContent className="space-y-2">
              {openings.length === 0 ? (
                <p className="text-xs text-slate-500">No job openings created yet.</p>
              ) : (
                openings.map((op) => (
                  <div
                    key={op.id}
                    className="flex items-center justify-between rounded-lg border border-slate-800 p-3 text-xs"
                  >
                    <span className="font-medium text-white">{op.title}</span>
                    <Badge>{op.status}</Badge>
                  </div>
                ))
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Candidates ({candidates.length})</CardTitle>
              <Button size="sm" onClick={() => setModalKind('candidate')}>
                <Plus className="h-3.5 w-3.5" /> Candidate
              </Button>
            </CardHeader>
            <CardContent className="space-y-2">
              {candidates.length === 0 ? (
                <p className="text-xs text-slate-500">No candidates tracked yet.</p>
              ) : (
                candidates.map((c) => (
                  <div
                    key={c.id}
                    className="flex items-center justify-between rounded-lg border border-slate-800 p-3 text-xs"
                  >
                    <div>
                      <div className="font-medium text-white">{c.full_name}</div>
                      <div className="text-slate-400">{c.email}</div>
                    </div>
                    <Badge variant="violet">{c.stage}</Badge>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>
      )}

      {activeTab === 'Attendance' && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <CalendarCheck className="h-4 w-4 text-emerald-400" /> Attendance Log
            </CardTitle>
            <Button size="sm" onClick={() => setModalKind('attendance')}>
              <Plus className="h-3.5 w-3.5" /> Log Attendance
            </Button>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={attendance}
              columns={[
                { key: 'employee_id', label: 'Employee ID' },
                { key: 'work_date', label: 'Date' },
                { key: 'status', label: 'Status' },
                { key: 'hours_worked', label: 'Hours', align: 'right' },
              ]}
              rowKey={(r) => r.id}
              loading={loading}
            />
          </CardContent>
        </Card>
      )}

      {activeTab === 'Leave' && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Leave Requests</CardTitle>
            <Button size="sm" onClick={() => setModalKind('leave')}>
              <Plus className="h-3.5 w-3.5" /> Request Leave
            </Button>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={leaves}
              columns={leaveColumns}
              rowKey={(r) => r.id}
              loading={loading}
            />
          </CardContent>
        </Card>
      )}

      {activeTab === 'Payroll' && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <DollarSign className="h-4 w-4 text-emerald-400" /> Payroll Records
            </CardTitle>
            <Button size="sm" onClick={() => setModalKind('payroll')}>
              <Plus className="h-3.5 w-3.5" /> Run Payroll Entry
            </Button>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={payroll}
              columns={payrollColumns}
              rowKey={(r) => r.id}
              loading={loading}
            />
          </CardContent>
        </Card>
      )}

      {activeTab === 'Documents' && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <FileText className="h-4 w-4 text-blue-400" /> Employee Documents
            </CardTitle>
            <Button size="sm" onClick={() => setModalKind('document')}>
              <Plus className="h-3.5 w-3.5" /> Register Document
            </Button>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={empDocs}
              columns={[
                { key: 'file_name', label: 'File' },
                { key: 'doc_type', label: 'Type' },
                { key: 'storage_key', label: 'Tenant Storage Key' },
              ]}
              rowKey={(r) => r.id}
              loading={loading}
            />
          </CardContent>
        </Card>
      )}

      {activeTab === 'Performance' && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <Star className="h-4 w-4 text-amber-400" /> Performance Tracking
            </CardTitle>
            <Button size="sm" onClick={() => setModalKind('performance')}>
              <Plus className="h-3.5 w-3.5" /> Add Review
            </Button>
          </CardHeader>
          <CardContent>
            <DataTable
              rows={reviews}
              columns={[
                { key: 'employee_id', label: 'Employee ID' },
                { key: 'review_cycle', label: 'Cycle' },
                { key: 'rating', label: 'Rating / 5', align: 'right' },
                { key: 'summary', label: 'Summary' },
              ]}
              rowKey={(r) => r.id}
              loading={loading}
            />
          </CardContent>
        </Card>
      )}

      <Modal
        open={modalKind !== null}
        onClose={() => {
          setModalKind(null);
          setFormError(null);
        }}
        title={`Create ${modalKind ?? ''}`}
      >
        <form onSubmit={submitForm} className="space-y-3">
          {modalKind === 'employee' && (
            <>
              <Input
                value={empCode}
                onChange={(e) => setEmpCode(e.target.value)}
                placeholder="Employee code (EMP-001)"
                required
              />
              <Input
                value={empName}
                onChange={(e) => setEmpName(e.target.value)}
                placeholder="Full name"
                required
              />
              <Input
                type="email"
                value={empEmail}
                onChange={(e) => setEmpEmail(e.target.value)}
                placeholder="Email"
                required
              />
              <Input
                value={empTitle}
                onChange={(e) => setEmpTitle(e.target.value)}
                placeholder="Job title"
                required
              />
              <Select value={empDeptId} onChange={(e) => setEmpDeptId(e.target.value)}>
                <option value="">No department</option>
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name}
                  </option>
                ))}
              </Select>
              <Input
                value={empLocation}
                onChange={(e) => setEmpLocation(e.target.value)}
                placeholder="Location"
              />
            </>
          )}
          {modalKind === 'department' && (
            <>
              <Input
                value={deptCode}
                onChange={(e) => setDeptCode(e.target.value)}
                placeholder="Code (ENG)"
                required
              />
              <Input
                value={deptName}
                onChange={(e) => setDeptName(e.target.value)}
                placeholder="Department name"
                required
              />
            </>
          )}
          {modalKind === 'opening' && (
            <Input
              value={openingTitle}
              onChange={(e) => setOpeningTitle(e.target.value)}
              placeholder="Role title"
              required
            />
          )}
          {modalKind === 'candidate' && (
            <>
              <Select
                value={candOpeningId}
                onChange={(e) => setCandOpeningId(e.target.value)}
                required
              >
                <option value="">Select job opening</option>
                {openings.map((o) => (
                  <option key={o.id} value={o.id}>
                    {o.title}
                  </option>
                ))}
              </Select>
              <Input
                value={candName}
                onChange={(e) => setCandName(e.target.value)}
                placeholder="Candidate name"
                required
              />
              <Input
                type="email"
                value={candEmail}
                onChange={(e) => setCandEmail(e.target.value)}
                placeholder="Candidate email"
                required
              />
            </>
          )}
          {['attendance', 'leave', 'payroll', 'document', 'performance'].includes(
            modalKind ?? '',
          ) && (
            <Select
              value={selectedEmpId}
              onChange={(e) => setSelectedEmpId(e.target.value)}
              required
            >
              <option value="">Select employee</option>
              {employees.map((emp) => (
                <option key={emp.id} value={emp.id}>
                  {emp.full_name} ({emp.employee_code})
                </option>
              ))}
            </Select>
          )}
          {modalKind === 'attendance' && (
            <Input type="date" value={workDate} onChange={(e) => setWorkDate(e.target.value)} />
          )}
          {modalKind === 'leave' && (
            <>
              <Select value={leaveType} onChange={(e) => setLeaveType(e.target.value)}>
                <option value="annual">Annual</option>
                <option value="sick">Sick</option>
                <option value="parental">Parental</option>
                <option value="unpaid">Unpaid</option>
              </Select>
              <Input
                type="date"
                value={leaveStart}
                onChange={(e) => setLeaveStart(e.target.value)}
              />
              <Input type="date" value={leaveEnd} onChange={(e) => setLeaveEnd(e.target.value)} />
            </>
          )}
          {modalKind === 'payroll' && (
            <>
              <Input
                value={payPeriod}
                onChange={(e) => setPayPeriod(e.target.value)}
                placeholder="Pay period (2026-12)"
              />
              <Input
                type="number"
                value={grossAmount}
                onChange={(e) => setGrossAmount(e.target.value)}
                placeholder="Gross"
              />
              <Input
                type="number"
                value={deductions}
                onChange={(e) => setDeductions(e.target.value)}
                placeholder="Deductions"
              />
            </>
          )}
          {modalKind === 'document' && (
            <Input
              value={docName}
              onChange={(e) => setDocName(e.target.value)}
              placeholder="File name (contract.pdf)"
              required
            />
          )}
          {modalKind === 'performance' && (
            <>
              <Input
                value={perfCycle}
                onChange={(e) => setPerfCycle(e.target.value)}
                placeholder="Cycle (2026-Q4)"
              />
              <Input
                type="number"
                min={1}
                max={5}
                value={perfRating}
                onChange={(e) => setPerfRating(e.target.value)}
              />
              <Textarea
                value={perfSummary}
                onChange={(e) => setPerfSummary(e.target.value)}
                placeholder="Performance summary"
              />
            </>
          )}
          {formError && <p className="text-xs text-rose-300">{formError}</p>}
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setModalKind(null)}>
              Cancel
            </Button>
            <Button type="submit">Save</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
