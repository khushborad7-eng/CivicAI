import React, { useState } from "react";
import { AlertTriangle, CheckCircle2, Clock, Flag, ShieldAlert, ThumbsUp } from "lucide-react";
import { Link } from "react-router-dom";
import { Button, Card, Textarea } from "@/components/ui/primitives";
import { api } from "@/services/api";
import type { DuplicateMatch, VerificationAction } from "@/types";
import { formatDateTime } from "@/utils/cn";

export function DuplicateWarning({ matches }: { matches: DuplicateMatch[] }) {
  if (!matches || matches.length === 0) return null;
  return (
    <Card className="border-amber-300 bg-amber-50/70 dark:border-amber-800 dark:bg-amber-950/30 p-4">
      <div className="flex items-start gap-3">
        <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-[#F59E0B]" />
        <div className="flex-1">
          <h4 className="text-sm font-bold text-amber-900 dark:text-amber-200">
            Possible Nearby Similar Reports Found ({matches.length})
          </h4>
          <p className="mt-0.5 text-xs text-amber-800 dark:text-amber-300">
            You can still submit your report, or review & support an existing nearby issue below.
          </p>
          <div className="mt-3 space-y-2">
            {matches.map((m) => (
              <div
                key={m.issue_id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-white dark:bg-slate-900 p-2.5 text-xs shadow-sm"
              >
                <div>
                  <span className="font-mono font-semibold text-[#2563EB]">{m.reference_code}</span>{" "}
                  <span className="font-medium">{m.title}</span>
                  <p className="text-slate-500">
                    {m.reason} • {Math.round(m.overall_score * 100)}% similarity
                  </p>
                </div>
                <Link to={`/app/issues/${m.issue_id}`} className="font-semibold text-[#2563EB] hover:underline">
                  View Issue
                </Link>
              </div>
            ))}
          </div>
        </div>
      </div>
    </Card>
  );
}

const VERIFICATION_OPTIONS: { action: VerificationAction; label: string; tone: string }[] = [
  { action: "CONFIRM_EXISTS", label: "Confirm Issue Exists", tone: "border-emerald-300 hover:bg-emerald-50 dark:border-emerald-800" },
  { action: "STILL_EXPERIENCING", label: "Still Experiencing", tone: "border-blue-300 hover:bg-blue-50 dark:border-blue-800" },
  { action: "BECOME_WORSE", label: "Issue Got Worse", tone: "border-amber-300 hover:bg-amber-50 dark:border-amber-800" },
  { action: "APPEARS_RESOLVED", label: "Appears Resolved", tone: "border-cyan-300 hover:bg-cyan-50 dark:border-cyan-800" },
  { action: "INACCURATE", label: "Report Inaccurate", tone: "border-red-300 hover:bg-red-50 dark:border-red-800" },
];

export function VerificationPanel({
  issueId,
  data,
  onSubmitted,
}: {
  issueId: string;
  data: any;
  onSubmitted: () => void;
}) {
  const [comment, setComment] = useState("");
  const [selected, setSelected] = useState<VerificationAction>("CONFIRM_EXISTS");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const submitVote = async () => {
    setLoading(true);
    setError("");
    try {
      await api.submitVerification(issueId, {
        action: selected,
        comment: comment.trim() || undefined,
      });
      setComment("");
      onSubmitted();
    } catch (err: any) {
      setError(err.message || "Could not submit verification");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card className="p-5 space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-base font-bold">Community Verification</h3>
          <p className="text-xs text-slate-500">
            Auditable neighbor validation (supports moderator review, 1 active vote per citizen)
          </p>
        </div>
        <div className="text-right">
          <p className="text-lg font-bold text-[#16A34A]">{data?.confirmations_count ?? 0} Confirmed</p>
          <p className="text-xs text-slate-500">{data?.flags_count ?? 0} Flagged</p>
        </div>
      </div>

      <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
        <div
          className="h-full rounded-full bg-gradient-to-r from-[#2563EB] to-[#16A34A] transition-all"
          style={{ width: `${data?.progress_percent ?? 0}%` }}
        />
      </div>

      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
        {VERIFICATION_OPTIONS.map((opt) => (
          <button
            key={opt.action}
            type="button"
            onClick={() => setSelected(opt.action)}
            className={`rounded-xl border px-3 py-2 text-left text-xs font-semibold transition ${opt.tone} ${
              selected === opt.action ? "ring-2 ring-[#2563EB] bg-blue-50/40 dark:bg-blue-950/30" : ""
            }`}
          >
            {opt.label}
          </button>
        ))}
      </div>

      <Textarea
        rows={2}
        placeholder="Optional observation note (e.g., passed this corner today)..."
        value={comment}
        onChange={(e) => setComment(e.target.value)}
      />

      {error && <p className="text-xs font-medium text-[#DC2626]">{error}</p>}

      <Button onClick={submitVote} disabled={loading} className="w-full">
        <CheckCircle2 className="h-4 w-4" /> {loading ? "Recording..." : "Submit Verification"}
      </Button>

      {data?.history?.length > 0 && (
        <div className="border-t border-slate-100 dark:border-slate-800 pt-3">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
            Recent Verification Activity
          </p>
          <div className="space-y-1.5 max-h-40 overflow-y-auto">
            {data.history.slice(0, 5).map((h: any) => (
              <div key={h.id} className="flex items-center justify-between text-xs text-slate-600 dark:text-slate-300">
                <span>{h.action.replace(/_/g, " ")}</span>
                <span className="text-[11px] text-slate-400">{formatDateTime(h.created_at)}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </Card>
  );
}
