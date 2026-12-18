import { Link } from "react-router-dom";
import { Card } from "@/components/ui/primitives";
import { PriorityBadge, StatusBadge } from "@/components/common/BadgesAndStats";
import type { IssueStatusHistory, IssueSummary } from "@/types";
import { formatDateTime } from "@/utils/cn";

export function IssueTable({
  issues,
  linkPrefix = "/app/issues",
}: {
  issues: IssueSummary[];
  linkPrefix?: string;
}) {
  return (
    <Card className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-900/50 text-xs uppercase text-slate-500">
          <tr>
            <th className="px-4 py-3">Code</th>
            <th className="px-4 py-3">Title & Area</th>
            <th className="px-4 py-3">Category</th>
            <th className="px-4 py-3">Priority</th>
            <th className="px-4 py-3">Status</th>
            <th className="px-4 py-3">Verifications</th>
            <th className="px-4 py-3">Created</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
          {issues.map((issue) => (
            <tr key={issue.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
              <td className="px-4 py-3 font-mono text-xs font-semibold text-[#2563EB]">
                <Link to={`${linkPrefix}/${issue.id}`} className="hover:underline">
                  {issue.reference_code}
                </Link>
              </td>
              <td className="px-4 py-3">
                <Link to={`${linkPrefix}/${issue.id}`} className="font-medium hover:text-[#2563EB]">
                  {issue.title}
                </Link>
                <p className="text-xs text-slate-500">{issue.location?.ward_area || issue.location?.address}</p>
              </td>
              <td className="px-4 py-3 text-xs">{issue.category_name || "General"}</td>
              <td className="px-4 py-3">
                <PriorityBadge priority={issue.priority} />
              </td>
              <td className="px-4 py-3">
                <StatusBadge status={issue.status} />
              </td>
              <td className="px-4 py-3 text-xs font-medium">{issue.confirmations_count}</td>
              <td className="px-4 py-3 text-xs text-slate-500">{formatDateTime(issue.created_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  );
}

export function IssueTimeline({ history }: { history: IssueStatusHistory[] }) {
  return (
    <div className="space-y-4">
      {history.map((item, idx) => (
        <div key={item.id} className="relative flex gap-3 pl-2">
          {idx !== history.length - 1 && (
            <span className="absolute left-[15px] top-6 h-full w-0.5 bg-slate-200 dark:bg-slate-700" />
          )}
          <span className="mt-1 h-3.5 w-3.5 shrink-0 rounded-full border-2 border-[#2563EB] bg-white dark:bg-slate-900" />
          <div className="flex-1 rounded-xl border border-slate-100 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-900/40 p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <StatusBadge status={item.new_status} />
              <span className="text-xs text-slate-500">{formatDateTime(item.created_at)}</span>
            </div>
            {item.explanation && (
              <p className="mt-1.5 text-xs text-slate-600 dark:text-slate-300">{item.explanation}</p>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
