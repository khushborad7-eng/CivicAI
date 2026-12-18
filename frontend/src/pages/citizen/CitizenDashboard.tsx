import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Award, CheckCircle2, Clock, FileText, PlusCircle, ShieldCheck } from "lucide-react";
import { Button, Card } from "@/components/ui/primitives";
import { LoadingSkeleton, StatCard } from "@/components/common/BadgesAndStats";
import { IssueCard } from "@/components/issues/IssueCard";
import { useAuth } from "@/contexts/AuthContext";
import { api } from "@/services/api";

export function CitizenDashboard() {
  const { user } = useAuth();
  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ["my-stats"],
    queryFn: api.myStats,
  });
  const { data: nearby } = useQuery({
    queryKey: ["nearby-dashboard"],
    queryFn: () => api.listIssues({ page_size: 6 }),
  });
  const { data: notifs } = useQuery({
    queryKey: ["notifs-dashboard"],
    queryFn: () => api.notifications(false),
  });

  if (statsLoading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-extrabold">
            Welcome back, {user?.profile?.full_name || user?.username}
          </h1>
          <p className="text-sm text-slate-500">
            Level: <span className="font-semibold text-[#2563EB]">{stats?.level || "Beginner"}</span> •{" "}
            {stats?.verifications_count || 0} community verifications contributed
          </p>
        </div>
        <Link to="/app/report">
          <Button>
            <PlusCircle className="h-4 w-4" /> Report New Problem
          </Button>
        </Link>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <StatCard title="My Reports" value={stats?.total_reports ?? 0} icon={FileText} />
        <StatCard title="Verified" value={stats?.verified_reports ?? 0} icon={ShieldCheck} accentColor="text-[#06B6D4] bg-cyan-50 dark:bg-cyan-950" />
        <StatCard title="Pending" value={stats?.pending_reports ?? 0} icon={Clock} accentColor="text-[#F59E0B] bg-amber-50 dark:bg-amber-950" />
        <StatCard title="Resolved" value={stats?.resolved_reports ?? 0} icon={CheckCircle2} accentColor="text-[#16A34A] bg-emerald-50 dark:bg-emerald-950" />
        <StatCard title="Hero Points" value={stats?.points ?? 0} subtitle={stats?.level} icon={Award} accentColor="text-violet-600 bg-violet-50 dark:bg-violet-950" />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-lg font-bold">Nearby Community Issues</h2>
            <Link to="/app/nearby" className="text-xs font-semibold text-[#2563EB] hover:underline">
              Explore All →
            </Link>
          </div>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {(nearby?.items || []).slice(0, 4).map((issue) => (
              <IssueCard key={issue.id} issue={issue} />
            ))}
          </div>
        </div>

        <Card className="p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-base font-bold">Recent Notifications</h2>
            <Link to="/app/notifications" className="text-xs text-[#2563EB] hover:underline">All</Link>
          </div>
          <div className="space-y-2.5">
            {(notifs?.items || []).slice(0, 5).map((n: any) => (
              <div key={n.id} className="rounded-xl bg-slate-50 dark:bg-slate-900/50 p-3 text-xs">
                <p className="font-semibold">{n.title}</p>
                <p className="mt-0.5 text-slate-500">{n.message}</p>
              </div>
            ))}
            {(notifs?.items || []).length === 0 && (
              <p className="text-xs text-slate-500">No recent notifications.</p>
            )}
          </div>
        </Card>
      </div>
    </div>
  );
}
