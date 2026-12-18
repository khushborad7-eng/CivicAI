import { Link } from "react-router-dom";
import { CheckCircle2, Heart, MapPin, MessageSquare, Users } from "lucide-react";
import { Card } from "@/components/ui/primitives";
import { PriorityBadge, StatusBadge } from "@/components/common/BadgesAndStats";
import type { IssueSummary } from "@/types";
import { formatDateTime, mediaUrl } from "@/utils/cn";

export function IssueCard({ issue, linkPrefix = "/app/issues" }: { issue: IssueSummary; linkPrefix?: string }) {
  const firstImg = issue.media?.find((m) => m.media_type !== "VIDEO");
  return (
    <Card className="overflow-hidden transition-all hover:shadow-md">
      {firstImg && (
        <div className="h-44 w-full overflow-hidden bg-slate-100 dark:bg-slate-800">
          <img
            src={mediaUrl(firstImg.annotated_url || firstImg.public_url)}
            alt={issue.title}
            className="h-full w-full object-cover"
          />
        </div>
      )}
      <div className="p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="font-mono text-xs font-semibold text-[#2563EB]">{issue.reference_code}</span>
          <div className="flex items-center gap-1.5">
            <PriorityBadge priority={issue.priority} />
            <StatusBadge status={issue.status} />
          </div>
        </div>
        <Link to={`${linkPrefix}/${issue.id}`} className="mt-2 block text-base font-bold hover:text-[#2563EB]">
          {issue.title}
        </Link>
        <p className="mt-1.5 line-clamp-2 text-sm text-slate-600 dark:text-slate-300">
          {issue.description}
        </p>

        {issue.location && (
          <p className="mt-3 flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400">
            <MapPin className="h-3.5 w-3.5 shrink-0 text-[#06B6D4]" />
            <span className="truncate">{issue.location.address}</span>
          </p>
        )}

        <div className="mt-4 flex items-center justify-between border-t border-slate-100 dark:border-slate-800 pt-3 text-xs text-slate-500">
          <div className="flex items-center gap-3">
            <span className="inline-flex items-center gap-1" title="Confirmations">
              <CheckCircle2 className="h-3.5 w-3.5 text-[#16A34A]" /> {issue.confirmations_count}
            </span>
            <span className="inline-flex items-center gap-1" title="Supporters">
              <Heart className="h-3.5 w-3.5 text-rose-500" /> {issue.support_count}
            </span>
            <span className="inline-flex items-center gap-1" title="Followers">
              <Users className="h-3.5 w-3.5 text-[#2563EB]" /> {issue.followers_count}
            </span>
          </div>
          <span>{formatDateTime(issue.created_at)}</span>
        </div>
      </div>
    </Card>
  );
}
