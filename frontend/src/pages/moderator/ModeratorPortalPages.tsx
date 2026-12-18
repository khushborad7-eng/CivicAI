import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { CheckCircle2, Flag, GitMerge, Shield, XCircle } from "lucide-react";
import { Button, Card, Input } from "@/components/ui/primitives";
import { LoadingSkeleton, PriorityBadge, StatusBadge } from "@/components/common/BadgesAndStats";
import { api } from "@/services/api";
import { formatDateTime } from "@/utils/cn";

export function ModeratorDashboard() {
  const qc = useQueryClient();
  const { data: queue, isLoading } = useQuery({
    queryKey: ["moderation-queue"],
    queryFn: api.moderationQueue,
  });
  const [dupSource, setDupSource] = useState("");
  const [dupTarget, setDupTarget] = useState("");
  const [dupMsg, setDupMsg] = useState("");

  if (isLoading) return <LoadingSkeleton rows={4} />;

  const handleStatus = async (issueId: string, newStatus: string, explanation: string) => {
    await api.updateIssueStatus(issueId, { new_status: newStatus, explanation });
    qc.invalidateQueries({ queryKey: ["moderation-queue"] });
  };

  const handleLinkDup = async (e: React.FormEvent) => {
    e.preventDefault();
    const res: any = await api.linkDuplicate({ source_issue_id: dupSource, target_issue_id: dupTarget });
    setDupMsg(res.message);
    setDupSource("");
    setDupTarget("");
    qc.invalidateQueries({ queryKey: ["moderation-queue"] });
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-extrabold flex items-center gap-2">
          <Shield className="h-6 w-6 text-[#2563EB]" /> Community Moderator Desk
        </h1>
        <p className="text-sm text-slate-500">
          Review community-verified reports, disputed votes, flagged comments, and duplicate issue links
        </p>
      </div>

      {/* Reports Pending Verification / Flagged */}
      <Card className="p-5 space-y-4">
        <h2 className="text-base font-bold">
          Reports Pending Review ({queue?.issues_for_review?.length ?? 0})
        </h2>
        <div className="space-y-3">
          {(queue?.issues_for_review || []).map((i: any) => (
            <div key={i.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 dark:border-slate-800 p-4">
              <div>
                <div className="flex items-center gap-2">
                  <Link to={`/app/issues/${i.id}`} className="font-mono text-xs font-bold text-[#2563EB] hover:underline">
                    {i.reference_code}
                  </Link>
                  <PriorityBadge priority={i.priority} />
                  <StatusBadge status={i.status} />
                </div>
                <p className="mt-1 font-semibold">{i.title}</p>
                <p className="text-xs text-slate-500">
                  {i.confirmations_count} confirmations • {i.flags_count} flags • {formatDateTime(i.created_at)}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button size="sm" onClick={() => handleStatus(i.id, "VERIFIED", "Verified by community moderator.")}>
                  <CheckCircle2 className="h-4 w-4" /> Verify
                </Button>
                <Button size="sm" variant="danger" onClick={() => handleStatus(i.id, "REJECTED", "Rejected after moderator review.")}>
                  <XCircle className="h-4 w-4" /> Reject
                </Button>
              </div>
            </div>
          ))}
          {(queue?.issues_for_review || []).length === 0 && (
            <p className="text-sm text-slate-500">No pending or flagged reports in the queue.</p>
          )}
        </div>
      </Card>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Flagged Comments Moderation */}
        <Card className="p-5 space-y-3">
          <h2 className="text-base font-bold flex items-center gap-2">
            <Flag className="h-4 w-4 text-[#F59E0B]" /> Flagged Comments ({queue?.flagged_comments?.length ?? 0})
          </h2>
          {(queue?.flagged_comments || []).map((c: any) => (
            <div key={c.id} className="rounded-xl bg-slate-50 dark:bg-slate-900/60 p-3 text-xs space-y-2">
              <p>{c.content}</p>
              <div className="flex gap-2">
                <Button
                  size="sm"
                  variant="danger"
                  onClick={async () => {
                    await api.moderateComment(c.id, true);
                    qc.invalidateQueries({ queryKey: ["moderation-queue"] });
                  }}
                >
                  Hide Comment
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={async () => {
                    await api.moderateComment(c.id, false);
                    qc.invalidateQueries({ queryKey: ["moderation-queue"] });
                  }}
                >
                  Clear Flag
                </Button>
              </div>
            </div>
          ))}
          {(queue?.flagged_comments || []).length === 0 && (
            <p className="text-xs text-slate-500">No flagged comments right now.</p>
          )}
        </Card>

        {/* Link Duplicate Reports */}
        <Card className="p-5 space-y-3">
          <h2 className="text-base font-bold flex items-center gap-2">
            <GitMerge className="h-4 w-4 text-[#06B6D4]" /> Link Duplicate Issue Records
          </h2>
          <p className="text-xs text-slate-500">
            Preserves original citizen reports & attribution while linking duplicates to a primary issue.
          </p>
          <form onSubmit={handleLinkDup} className="space-y-3">
            <Input required placeholder="Duplicate Issue ID (UUID)" value={dupSource} onChange={(e) => setDupSource(e.target.value)} />
            <Input required placeholder="Primary Issue ID (UUID)" value={dupTarget} onChange={(e) => setDupTarget(e.target.value)} />
            <Button type="submit" size="sm">Link Duplicate</Button>
            {dupMsg && <p className="text-xs text-[#16A34A]">{dupMsg}</p>}
          </form>
        </Card>
      </div>
    </div>
  );
}
