import { Award, ShieldCheck, Trophy } from "lucide-react";
import { Card } from "@/components/ui/primitives";

export function RewardCard({
  points,
  level,
  nextLevel,
  pointsToNext,
}: {
  points: number;
  level: string;
  nextLevel?: string | null;
  pointsToNext?: number;
}) {
  return (
    <Card className="bg-gradient-to-br from-[#101B35] to-[#1E3A8A] p-6 text-white">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-cyan-300">Citizen Rank</p>
          <h3 className="mt-1 text-2xl font-extrabold">{level}</h3>
        </div>
        <div className="rounded-2xl bg-white/10 p-3">
          <Trophy className="h-7 w-7 text-amber-300" />
        </div>
      </div>
      <p className="mt-4 text-3xl font-bold">{points} pts</p>
      {nextLevel ? (
        <p className="mt-1 text-xs text-slate-200">
          {pointsToNext} points away from <span className="font-semibold text-cyan-300">{nextLevel}</span>
        </p>
      ) : (
        <p className="mt-1 text-xs text-cyan-300">Top Civic Champion tier reached!</p>
      )}
    </Card>
  );
}

export function AchievementBadge({ badge }: { badge: any }) {
  return (
    <Card
      className={`p-4 transition ${
        badge.earned ? "border-blue-300 dark:border-blue-800" : "opacity-60 grayscale"
      }`}
    >
      <div className="flex items-start gap-3">
        <div
          className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-white"
          style={{ backgroundColor: badge.color || "#2563EB" }}
        >
          <Award className="h-5 w-5" />
        </div>
        <div>
          <div className="flex items-center gap-2">
            <h4 className="text-sm font-bold">{badge.name}</h4>
            {badge.earned && <ShieldCheck className="h-4 w-4 text-[#16A34A]" />}
          </div>
          <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{badge.description}</p>
          <p className="mt-1 text-[11px] font-semibold text-[#2563EB]">+{badge.points_bonus} bonus pts</p>
        </div>
      </div>
    </Card>
  );
}

export function LeaderboardTable({ entries }: { entries: any[] }) {
  return (
    <Card className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-900/50 text-xs uppercase text-slate-500">
          <tr>
            <th className="px-4 py-3">Rank</th>
            <th className="px-4 py-3">Citizen</th>
            <th className="px-4 py-3">Ward / Area</th>
            <th className="px-4 py-3">Level</th>
            <th className="px-4 py-3 text-right">Points</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
          {entries.map((e) => (
            <tr key={e.user_id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
              <td className="px-4 py-3 font-bold">#{e.rank}</td>
              <td className="px-4 py-3">
                <p className="font-semibold">{e.full_name || e.username}</p>
                <p className="text-xs text-slate-500">@{e.username}</p>
              </td>
              <td className="px-4 py-3 text-xs">{e.ward_area || "City-Wide"}</td>
              <td className="px-4 py-3">
                <span className="rounded-full bg-blue-50 dark:bg-blue-950 px-2.5 py-0.5 text-xs font-semibold text-[#2563EB]">
                  {e.level}
                </span>
              </td>
              <td className="px-4 py-3 text-right font-bold text-[#101B35] dark:text-white">{e.points}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  );
}
