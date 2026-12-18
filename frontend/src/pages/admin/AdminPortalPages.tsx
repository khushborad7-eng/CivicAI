import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  AlertOctagon,
  Bot,
  Building2,
  CheckCircle2,
  Clock,
  Download,
  RefreshCw,
  ShieldAlert,
  TrendingUp,
  Users,
} from "lucide-react";
import { Button, Card, Input, Select } from "@/components/ui/primitives";
import {
  ConfirmationDialog,
  LoadingSkeleton,
  PriorityBadge,
  StatCard,
  StatusBadge,
} from "@/components/common/BadgesAndStats";
import { api, getStoredTokens } from "@/services/api";
import { formatDateTime } from "@/utils/cn";

export function AdminDashboard() {
  const qc = useQueryClient();
  const { data: overview, isLoading } = useQuery({ queryKey: ["admin-overview"], queryFn: api.adminOverview });
  const { data: issuesData } = useQuery({ queryKey: ["admin-issues"], queryFn: () => api.listIssues({ page_size: 25 }) });
  const { data: departments = [] } = useQuery({ queryKey: ["departments"], queryFn: api.departments });
  const { data: staffList = [] } = useQuery({ queryKey: ["staff-list"], queryFn: api.staffList });

  const [assigningId, setAssigningId] = useState<string | null>(null);
  const [deptId, setDeptId] = useState("");
  const [staffUserId, setStaffUserId] = useState("");
  const [instructions, setInstructions] = useState("");

  if (isLoading) return <LoadingSkeleton rows={4} />;

  const handleAssign = async (issueId: string) => {
    if (!deptId) return;
    await api.assignIssue(issueId, {
      department_id: deptId,
      staff_user_id: staffUserId || undefined,
      work_instructions: instructions || undefined,
    });
    setAssigningId(null);
    setInstructions("");
    qc.invalidateQueries({ queryKey: ["admin-issues"] });
    qc.invalidateQueries({ queryKey: ["admin-overview"] });
  };

  const downloadCsv = () => {
    const base = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";
    const { accessToken } = getStoredTokens();
    fetch(`${base}/reports/export?format=csv`, {
      headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : {},
    })
      .then((r) => r.blob())
      .then((blob) => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "civicai_issues_report.csv";
        a.click();
      });
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-extrabold flex items-center gap-2">
            <ShieldAlert className="h-6 w-6 text-[#2563EB]" /> Administrator Command Center
          </h1>
          <p className="text-sm text-slate-500">Issue verification, departmental dispatch, resolution approval, and platform governance</p>
        </div>
        <Button variant="outline" size="sm" onClick={downloadCsv}>
          <Download className="h-4 w-4" /> Export CSV Report
        </Button>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard title="Total Reports" value={overview?.total_reports ?? 0} icon={TrendingUp} />
        <StatCard title="Pending Verification" value={overview?.pending_verification ?? 0} icon={Clock} accentColor="text-[#F59E0B] bg-amber-50 dark:bg-amber-950" />
        <StatCard title="Critical Issues" value={overview?.critical_issues ?? 0} icon={AlertOctagon} accentColor="text-[#DC2626] bg-red-50 dark:bg-red-950" />
        <StatCard title="Resolved / Closed" value={overview?.resolved_issues ?? 0} icon={CheckCircle2} accentColor="text-[#16A34A] bg-emerald-50 dark:bg-emerald-950" />
      </div>

      <Card className="p-5 space-y-4">
        <h2 className="text-base font-bold">Issue Assignment & Resolution Approval Queue</h2>
        <div className="space-y-3">
          {(issuesData?.items || []).map((issue) => (
            <div key={issue.id} className="rounded-xl border border-slate-200 dark:border-slate-800 p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <Link to={`/app/issues/${issue.id}`} className="font-mono text-xs font-bold text-[#2563EB] hover:underline">
                      {issue.reference_code}
                    </Link>
                    <PriorityBadge priority={issue.priority} />
                    <StatusBadge status={issue.status} />
                  </div>
                  <p className="mt-1 font-semibold">{issue.title}</p>
                  <p className="text-xs text-slate-500">
                    {issue.category_name} • {issue.assigned_department_name || "Unassigned"} • {issue.confirmations_count} confirmations
                  </p>
                </div>

                <div className="flex flex-wrap gap-2">
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      setAssigningId(assigningId === issue.id ? null : issue.id);
                      setDeptId(issue.assigned_department_id || departments[0]?.id || "");
                    }}
                  >
                    Assign Dept
                  </Button>
                  {issue.status === "RESOLVED" && (
                    <Button
                      size="sm"
                      onClick={async () => {
                        await api.approveResolution(issue.id);
                        qc.invalidateQueries({ queryKey: ["admin-issues"] });
                      }}
                    >
                      Approve & Close
                    </Button>
                  )}
                </div>
              </div>

              {assigningId === issue.id && (
                <div className="grid grid-cols-1 gap-3 rounded-xl bg-slate-50 dark:bg-slate-900/60 p-3 sm:grid-cols-4">
                  <Select value={deptId} onChange={(e) => setDeptId(e.target.value)}>
                    {departments.map((d) => (
                      <option key={d.id} value={d.id}>{d.name}</option>
                    ))}
                  </Select>
                  <Select value={staffUserId} onChange={(e) => setStaffUserId(e.target.value)}>
                    <option value="">Any Dept Staff</option>
                    {staffList.map((s: any) => (
                      <option key={s.user_id} value={s.user_id}>{s.full_name} ({s.department_name})</option>
                    ))}
                  </Select>
                  <Input
                    placeholder="Work instructions..."
                    value={instructions}
                    onChange={(e) => setInstructions(e.target.value)}
                  />
                  <Button size="sm" onClick={() => handleAssign(issue.id)}>Confirm Assignment</Button>
                </div>
              )}
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}

export function UserManagementPage() {
  const qc = useQueryClient();
  const { data: users = [], isLoading } = useQuery({ queryKey: ["admin-users"], queryFn: api.adminUsers });
  const { data: departments = [] } = useQuery({ queryKey: ["departments"], queryFn: api.departments });
  const [confirmUser, setConfirmUser] = useState<{ id: string; role: string; is_active: boolean } | null>(null);

  if (isLoading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="space-y-5">
      <h1 className="font-display text-2xl font-extrabold flex items-center gap-2">
        <Users className="h-6 w-6 text-[#2563EB]" /> Users & Role Governance
      </h1>
      <Card className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-900/50 text-xs uppercase text-slate-500">
            <tr>
              <th className="px-4 py-3">User</th>
              <th className="px-4 py-3">Email</th>
              <th className="px-4 py-3">Role</th>
              <th className="px-4 py-3">Points</th>
              <th className="px-4 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
            {users.map((u: any) => (
              <tr key={u.id}>
                <td className="px-4 py-3 font-medium">{u.full_name || u.username}</td>
                <td className="px-4 py-3 text-xs text-slate-500">{u.email}</td>
                <td className="px-4 py-3">
                  <Select
                    className="w-48"
                    value={u.role}
                    onChange={(e) =>
                      setConfirmUser({ id: u.id, role: e.target.value, is_active: u.is_active })
                    }
                  >
                    {["CITIZEN", "COMMUNITY_MODERATOR", "DEPARTMENT_STAFF", "ADMINISTRATOR"].map((r) => (
                      <option key={r} value={r}>{r}</option>
                    ))}
                  </Select>
                </td>
                <td className="px-4 py-3 text-xs">{u.points}</td>
                <td className="px-4 py-3">
                  <Button
                    size="sm"
                    variant={u.is_active ? "outline" : "danger"}
                    onClick={() =>
                      setConfirmUser({ id: u.id, role: u.role, is_active: !u.is_active })
                    }
                  >
                    {u.is_active ? "Active" : "Suspended"}
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      <ConfirmationDialog
        open={!!confirmUser}
        title="Confirm User Governance Change"
        message={`Apply role=${confirmUser?.role} and active=${confirmUser?.is_active}? This action is logged in audit logs.`}
        onCancel={() => setConfirmUser(null)}
        onConfirm={async () => {
          if (!confirmUser) return;
          await api.adminUpdateUser(confirmUser.id, {
            role: confirmUser.role,
            is_active: confirmUser.is_active,
            department_id: departments[0]?.id,
          });
          setConfirmUser(null);
          qc.invalidateQueries({ queryKey: ["admin-users"] });
        }}
      />
    </div>
  );
}

export function DepartmentManagementPage() {
  const qc = useQueryClient();
  const { data: departments = [] } = useQuery({ queryKey: ["departments"], queryFn: api.departments });
  const { data: categories = [] } = useQuery({ queryKey: ["categories"], queryFn: api.categories });
  const { data: auditLogs = [] } = useQuery({ queryKey: ["audit-logs"], queryFn: api.auditLogs });

  const [deptName, setDeptName] = useState("");
  const [deptCode, setDeptCode] = useState("");
  const [catName, setCatName] = useState("");

  return (
    <div className="space-y-6">
      <h1 className="font-display text-2xl font-extrabold flex items-center gap-2">
        <Building2 className="h-6 w-6 text-[#2563EB]" /> Departments, Categories & Audit Logs
      </h1>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card className="p-5 space-y-4">
          <h2 className="text-base font-bold">Departments ({departments.length})</h2>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              await api.createDepartment({ name: deptName, code: deptCode, sla_hours: 48 });
              setDeptName("");
              setDeptCode("");
              qc.invalidateQueries({ queryKey: ["departments"] });
            }}
            className="flex gap-2"
          >
            <Input required placeholder="Department name" value={deptName} onChange={(e) => setDeptName(e.target.value)} />
            <Input required className="w-28" placeholder="CODE" value={deptCode} onChange={(e) => setDeptCode(e.target.value)} />
            <Button type="submit" size="sm">Add</Button>
          </form>
          <div className="space-y-2">
            {departments.map((d) => (
              <div key={d.id} className="flex items-center justify-between rounded-xl bg-slate-50 dark:bg-slate-900/50 px-3 py-2 text-xs">
                <span className="font-semibold">{d.name} ({d.code})</span>
                <span className="text-slate-500">SLA: {d.sla_hours}h</span>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-5 space-y-4">
          <h2 className="text-base font-bold">Issue Categories ({categories.length})</h2>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              await api.createCategory({
                name: catName,
                slug: catName.toLowerCase().replace(/\s+/g, "-"),
                default_department_id: departments[0]?.id,
              });
              setCatName("");
              qc.invalidateQueries({ queryKey: ["categories"] });
            }}
            className="flex gap-2"
          >
            <Input required placeholder="New category name" value={catName} onChange={(e) => setCatName(e.target.value)} />
            <Button type="submit" size="sm">Add</Button>
          </form>
          <div className="space-y-2">
            {categories.map((c) => (
              <div key={c.id} className="flex items-center justify-between rounded-xl bg-slate-50 dark:bg-slate-900/50 px-3 py-2 text-xs">
                <span className="font-semibold">{c.name}</span>
                <PriorityBadge priority={c.default_priority} />
              </div>
            ))}
          </div>
        </Card>
      </div>

      <Card className="p-5 space-y-3">
        <h2 className="text-base font-bold">Recent Platform Audit Logs</h2>
        <div className="max-h-64 space-y-1.5 overflow-y-auto text-xs">
          {auditLogs.map((log: any) => (
            <div key={log.id} className="flex items-center justify-between rounded-lg bg-slate-50 dark:bg-slate-900/50 px-3 py-2">
              <span>
                <strong className="text-[#2563EB]">{log.action}</strong> • {log.resource_type} ({log.resource_id?.slice(0, 8)})
              </span>
              <span className="text-slate-400">{formatDateTime(log.created_at)}</span>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}

export function AIInsightsPage() {
  const qc = useQueryClient();
  const { data: ml, isLoading } = useQuery({ queryKey: ["ml-insights"], queryFn: api.mlInsights });
  const { data: settings } = useQuery({ queryKey: ["admin-settings"], queryFn: api.adminSettings });
  const [question, setQuestion] = useState("");
  const [aiReply, setAiReply] = useState("");

  if (isLoading) return <LoadingSkeleton rows={4} />;

  const askAdminAI = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim()) return;
    const res = await api.adminAIInsights(question);
    setAiReply(res.answer);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-extrabold">AI, ML Predictions & Hotspot Insights</h1>
          <p className="text-sm text-slate-500">Scikit-learn evaluation metrics, DBSCAN clusters, recurring wards, and Admin AI Copilot</p>
        </div>
        <Button
          size="sm"
          variant="outline"
          onClick={async () => {
            await api.retrainML();
            qc.invalidateQueries({ queryKey: ["ml-insights"] });
          }}
        >
          <RefreshCw className="h-4 w-4" /> Retrain Scikit-learn Models
        </Button>
      </div>

      {/* Admin GenAI Copilot */}
      <Card className="p-5 space-y-3">
        <h2 className="text-base font-bold flex items-center gap-2">
          <Bot className="h-5 w-5 text-[#2563EB]" /> Admin AI Executive Assistant
        </h2>
        <form onSubmit={askAdminAI} className="flex gap-2">
          <Input
            placeholder="Ask e.g., 'Summarize complaint trends and hotspots requiring immediate attention'"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />
          <Button type="submit">Analyze</Button>
        </form>
        {aiReply && (
          <div className="rounded-xl bg-blue-50/70 dark:bg-blue-950/30 p-4 text-sm text-slate-800 dark:text-slate-200">
            {aiReply}
          </div>
        )}
      </Card>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card className="p-5 space-y-3">
          <h3 className="text-base font-bold">Model Evaluation & Runtime Config</h3>
          <pre className="overflow-x-auto rounded-xl bg-slate-900 p-4 text-xs text-cyan-300">
            {JSON.stringify({ model_metrics: ml?.model_metrics, ai_runtime: settings?.ai_runtime }, null, 2)}
          </pre>
        </Card>

        <Card className="p-5 space-y-3">
          <h3 className="text-base font-bold">Predicted Recurring Problem Areas</h3>
          {(ml?.recurring_areas || []).map((r: any, idx: number) => (
            <div key={idx} className="rounded-xl bg-slate-50 dark:bg-slate-900/50 p-3 text-xs">
              <p className="font-bold">{r.ward_area} — {r.category}</p>
              <p className="text-slate-500">
                {r.historical_count} historical incidents • Risk score: {r.recurrence_risk_score}
              </p>
              <p className="mt-1 text-[#2563EB]">{r.recommendation}</p>
            </div>
          ))}
          {(ml?.recurring_areas || []).length === 0 && (
            <p className="text-xs text-slate-500">No recurring patterns detected yet.</p>
          )}
        </Card>
      </div>
    </div>
  );
}
