import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Bot, CheckCircle2, Clock, Send, ShieldCheck, TrendingUp, Users } from "lucide-react";
import { Button, Card, Input, Select, Textarea } from "@/components/ui/primitives";
import { LoadingSkeleton, StatCard } from "@/components/common/BadgesAndStats";
import {
  AchievementBadge,
  LeaderboardTable,
  RewardCard,
} from "@/components/gamification/GamificationWidgets";
import { useAuth } from "@/contexts/AuthContext";
import { api } from "@/services/api";
import { formatDateTime } from "@/utils/cn";

export function AIChatPage() {
  const [language, setLanguage] = useState<"en" | "hi" | "gu">("en");
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<Array<{ role: "user" | "assistant"; text: string; refs?: any[] }>>([
    {
      role: "assistant",
      text: "Hello! I am the CivicAI Community Assistant. Ask me how verification works, report a neighborhood issue, or ask for public issues near you (English, Hindi, or Gujarati).",
    },
  ]);
  const [sending, setSending] = useState(false);

  const sendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    const userText = input;
    setMessages((m) => [...m, { role: "user", text: userText }]);
    setInput("");
    setSending(true);
    try {
      const res = await api.communityChat(userText, language);
      setMessages((m) => [...m, { role: "assistant", text: res.reply, refs: res.referenced_issues }]);
    } catch (err: any) {
      setMessages((m) => [...m, { role: "assistant", text: err.message || "Error contacting assistant." }]);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-extrabold flex items-center gap-2">
            <Bot className="h-6 w-6 text-[#2563EB]" /> CivicAI Assistant
          </h1>
          <p className="text-sm text-slate-500">Grounded in authorized database context with prompt-injection protection</p>
        </div>
        <Select className="w-40" value={language} onChange={(e) => setLanguage(e.target.value as any)}>
          <option value="en">English</option>
          <option value="hi">Hindi (हिन्दी)</option>
          <option value="gu">Gujarati (ગુજરાતી)</option>
        </Select>
      </div>

      <Card className="flex h-[520px] flex-col p-5">
        <div className="flex-1 space-y-3 overflow-y-auto pr-1">
          {messages.map((m, idx) => (
            <div key={idx} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div
                className={`max-w-[82%] rounded-2xl px-4 py-3 text-sm whitespace-pre-line ${
                  m.role === "user"
                    ? "bg-[#2563EB] text-white"
                    : "bg-slate-100 dark:bg-slate-800 text-slate-900 dark:text-slate-100"
                }`}
              >
                {m.text}
              </div>
            </div>
          ))}
        </div>
        <form onSubmit={sendMessage} className="mt-4 flex gap-2 border-t border-slate-100 dark:border-slate-800 pt-3">
          <Input
            placeholder="Ask about nearby issues, how verification works, or describe a problem..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
          <Button type="submit" disabled={sending}>
            <Send className="h-4 w-4" />
          </Button>
        </form>
      </Card>
    </div>
  );
}

const CHART_COLORS = ["#2563EB", "#06B6D4", "#16A34A", "#F59E0B", "#DC2626", "#7C3AED"];

export function ImpactPage() {
  const [categoryId, setCategoryId] = useState("");
  const [departmentId, setDepartmentId] = useState("");
  const [wardArea, setWardArea] = useState("");

  const { data: categories = [] } = useQuery({ queryKey: ["categories"], queryFn: api.categories });
  const { data: departments = [] } = useQuery({ queryKey: ["departments"], queryFn: api.departments });
  const { data, isLoading } = useQuery({
    queryKey: ["impact-page", categoryId, departmentId, wardArea],
    queryFn: () =>
      api.impactDashboard({
        category_id: categoryId || undefined,
        department_id: departmentId || undefined,
        ward_area: wardArea || undefined,
      }),
  });

  if (isLoading) return <LoadingSkeleton rows={4} />;
  const kpis = data?.kpis || {};

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-extrabold">Community Impact Dashboard</h1>
        <p className="text-sm text-slate-500">Real-time database analytics across verification, resolution, and departmental performance</p>
      </div>

      <Card className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-3">
        <Select value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
          <option value="">All Categories</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>{c.name}</option>
          ))}
        </Select>
        <Select value={departmentId} onChange={(e) => setDepartmentId(e.target.value)}>
          <option value="">All Departments</option>
          {departments.map((d) => (
            <option key={d.id} value={d.id}>{d.name}</option>
          ))}
        </Select>
        <Input placeholder="Filter by ward / area..." value={wardArea} onChange={(e) => setWardArea(e.target.value)} />
      </Card>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard title="Total Issues" value={kpis.total_issues ?? 0} icon={TrendingUp} />
        <StatCard title="Verification Rate" value={`${kpis.verification_rate ?? 0}%`} icon={ShieldCheck} accentColor="text-[#06B6D4] bg-cyan-50 dark:bg-cyan-950" />
        <StatCard title="Resolution Rate" value={`${kpis.resolution_rate ?? 0}%`} icon={CheckCircle2} accentColor="text-[#16A34A] bg-emerald-50 dark:bg-emerald-950" />
        <StatCard title="Avg Resolution" value={`${kpis.avg_resolution_hours ?? 0} hrs`} subtitle={`${kpis.active_contributors ?? 0} active contributors`} icon={Clock} accentColor="text-[#F59E0B] bg-amber-50 dark:bg-amber-950" />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <h3 className="mb-4 text-base font-bold">Monthly Report & Resolution Trends</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data?.monthly_trends || []}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="month" fontSize={12} />
                <YAxis fontSize={12} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="reported" stroke="#2563EB" strokeWidth={2.5} />
                <Line type="monotone" dataKey="resolved" stroke="#16A34A" strokeWidth={2.5} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="mb-4 text-base font-bold">Category Distribution</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={data?.category_distribution || []} dataKey="count" nameKey="name" outerRadius={85} label>
                  {(data?.category_distribution || []).map((_: any, idx: number) => (
                    <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5 lg:col-span-2">
          <h3 className="mb-4 text-base font-bold">Department Resolution Performance</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.department_performance || []}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="name" fontSize={11} />
                <YAxis fontSize={12} />
                <Tooltip />
                <Legend />
                <Bar dataKey="total_assigned" name="Assigned" fill="#2563EB" radius={[6, 6, 0, 0]} />
                <Bar dataKey="resolved" name="Resolved" fill="#16A34A" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
    </div>
  );
}

export function LeaderboardPage() {
  const [period, setPeriod] = useState("all_time");
  const [ward, setWard] = useState("");
  const { data, isLoading } = useQuery({
    queryKey: ["leaderboard", period, ward],
    queryFn: () => api.leaderboard(period, ward || undefined),
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-extrabold">Community Hero Leaderboard</h1>
          <p className="text-sm text-slate-500">Recognizing verified reporting, neighbor validations, and evidence contributions</p>
        </div>
        <div className="flex gap-2">
          <Select value={period} onChange={(e) => setPeriod(e.target.value)} className="w-40">
            <option value="all_time">All-Time</option>
            <option value="monthly">Monthly</option>
            <option value="weekly">Weekly</option>
            <option value="area">By Ward/Area</option>
          </Select>
          {period === "area" && (
            <Input placeholder="Ward name..." value={ward} onChange={(e) => setWard(e.target.value)} className="w-44" />
          )}
        </div>
      </div>

      {isLoading ? <LoadingSkeleton rows={3} /> : <LeaderboardTable entries={data?.entries || []} />}
    </div>
  );
}

export function AchievementsPage() {
  const { data, isLoading } = useQuery({ queryKey: ["my-gamification"], queryFn: api.myGamification });
  if (isLoading) return <LoadingSkeleton rows={3} />;

  return (
    <div className="space-y-6">
      <h1 className="font-display text-2xl font-extrabold">My Achievements & Rewards</h1>
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <RewardCard
          points={data?.points ?? 0}
          level={data?.level ?? "Beginner"}
          nextLevel={data?.next_level}
          pointsToNext={data?.points_to_next}
        />
        <Card className="lg:col-span-2 p-5">
          <h3 className="mb-3 text-base font-bold">Point Ledger (Anti-Abuse Protected)</h3>
          <div className="space-y-2 max-h-52 overflow-y-auto">
            {(data?.recent_transactions || []).map((t: any) => (
              <div key={t.id} className="flex items-center justify-between rounded-xl bg-slate-50 dark:bg-slate-900/50 px-3 py-2 text-xs">
                <div>
                  <p className="font-semibold">{t.reason}</p>
                  <p className="text-slate-400">{formatDateTime(t.created_at)}</p>
                </div>
                <span className={`font-bold ${t.points_delta >= 0 ? "text-[#16A34A]" : "text-[#DC2626]"}`}>
                  {t.points_delta >= 0 ? `+${t.points_delta}` : t.points_delta} pts
                </span>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div>
        <h2 className="mb-3 font-display text-lg font-bold">Civic Badges</h2>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {(data?.badges || []).map((b: any) => (
            <AchievementBadge key={b.id} badge={b} />
          ))}
        </div>
      </div>
    </div>
  );
}

export function NotificationsPage() {
  const qc = useQueryClient();
  const { data } = useQuery({ queryKey: ["notifications-page"], queryFn: () => api.notifications(false) });

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="font-display text-2xl font-extrabold">Notifications</h1>
        <Button
          size="sm"
          variant="outline"
          onClick={async () => {
            await api.markAllRead();
            qc.invalidateQueries({ queryKey: ["notifications-page"] });
          }}
        >
          Mark All Read
        </Button>
      </div>
      <div className="space-y-2.5">
        {(data?.items || []).map((n: any) => (
          <Card key={n.id} className={`p-4 ${!n.is_read ? "border-blue-300 dark:border-blue-800" : ""}`}>
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-sm font-bold">{n.title}</p>
                <p className="mt-0.5 text-xs text-slate-600 dark:text-slate-300">{n.message}</p>
                <p className="mt-1 text-[11px] text-slate-400">{formatDateTime(n.created_at)}</p>
              </div>
              {!n.is_read && (
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={async () => {
                    await api.markNotificationRead(n.id);
                    qc.invalidateQueries({ queryKey: ["notifications-page"] });
                  }}
                >
                  Mark read
                </Button>
              )}
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}

export function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const [fullName, setFullName] = useState(user?.profile?.full_name || "");
  const [wardArea, setWardArea] = useState(user?.profile?.ward_area || "");
  const [bio, setBio] = useState(user?.profile?.bio || "");
  const [saved, setSaved] = useState(false);

  const { data: prefs, refetch: refetchPrefs } = useQuery({
    queryKey: ["notif-prefs"],
    queryFn: api.getNotificationPrefs,
  });

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.updateMe({ full_name: fullName, ward_area: wardArea, bio });
    await refreshUser();
    setSaved(true);
  };

  const togglePref = async (key: string, currentVal: boolean) => {
    await api.updateNotificationPrefs({ [key]: !currentVal });
    refetchPrefs();
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <h1 className="font-display text-2xl font-extrabold">Profile & Preferences</h1>
      <Card className="p-6">
        <form onSubmit={saveProfile} className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold">Full Name</label>
              <Input value={fullName} onChange={(e) => setFullName(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Ward / Area</label>
              <Input value={wardArea} onChange={(e) => setWardArea(e.target.value)} />
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Bio</label>
            <Textarea rows={3} value={bio} onChange={(e) => setBio(e.target.value)} />
          </div>
          <Button type="submit">Save Profile</Button>
          {saved && <span className="ml-3 text-xs text-[#16A34A]">Profile updated!</span>}
        </form>
      </Card>

      {prefs && (
        <Card className="p-6 space-y-3">
          <h3 className="text-base font-bold">Notification Preferences</h3>
          <p className="text-xs text-slate-500">Email/SMS/WhatsApp channels activate only when external provider credentials are configured.</p>
          {Object.entries(prefs).map(([k, v]) => (
            <label key={k} className="flex items-center justify-between rounded-xl bg-slate-50 dark:bg-slate-900/50 px-4 py-2.5 text-sm">
              <span className="capitalize">{k.replace(/_/g, " ")}</span>
              <input type="checkbox" checked={Boolean(v)} onChange={() => togglePref(k, Boolean(v))} className="h-4 w-4 accent-[#2563EB]" />
            </label>
          ))}
        </Card>
      )}
    </div>
  );
}
