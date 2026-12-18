import React, { useState } from "react";
import { useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Flag, Heart, MapPin, MessageSquare, Share2, Star, Users } from "lucide-react";
import { Button, Card, Textarea } from "@/components/ui/primitives";
import { LoadingSkeleton, PriorityBadge, StatusBadge } from "@/components/common/BadgesAndStats";
import { IssueTimeline } from "@/components/issues/IssueTableAndTimeline";
import { AIAnalysisCard } from "@/components/ai/AIAnalysisCard";
import { VerificationPanel } from "@/components/issues/VerificationAndDuplicates";
import { IssueMap } from "@/components/maps/IssueMap";
import { useAuth } from "@/contexts/AuthContext";
import { api } from "@/services/api";
import { formatDateTime, mediaUrl } from "@/utils/cn";

export function IssueDetailsPage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const qc = useQueryClient();

  const [commentText, setCommentText] = useState("");
  const [fbRating, setFbRating] = useState(5);
  const [fbComments, setFbComments] = useState("");
  const [fbDone, setFbDone] = useState(false);

  const { data: issue, isLoading } = useQuery({
    queryKey: ["issue-detail", id],
    queryFn: () => api.getIssue(id!),
    enabled: !!id,
  });
  const { data: verifData } = useQuery({
    queryKey: ["issue-verifs", id],
    queryFn: () => api.getVerifications(id!),
    enabled: !!id,
  });
  const { data: comments = [] } = useQuery({
    queryKey: ["issue-comments", id],
    queryFn: () => api.getComments(id!),
    enabled: !!id,
  });

  if (isLoading || !issue) return <LoadingSkeleton rows={5} />;

  const refreshAll = () => {
    qc.invalidateQueries({ queryKey: ["issue-detail", id] });
    qc.invalidateQueries({ queryKey: ["issue-verifs", id] });
    qc.invalidateQueries({ queryKey: ["issue-comments", id] });
  };

  const handleComment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!commentText.trim()) return;
    await api.postComment(issue.id, commentText, false);
    setCommentText("");
    refreshAll();
  };

  const handleFeedback = async (reopen: boolean) => {
    await api.submitFeedback(issue.id, {
      rating: fbRating,
      is_actually_resolved: !reopen,
      request_reopen: reopen,
      comments: fbComments,
    });
    setFbDone(true);
    refreshAll();
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <Card className="p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-sm font-bold text-[#2563EB]">{issue.reference_code}</span>
            <PriorityBadge priority={issue.priority} />
            <StatusBadge status={issue.status} />
            <span className="rounded-full bg-slate-100 dark:bg-slate-800 px-2.5 py-0.5 text-xs font-medium">
              {issue.category_name}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <Button
              size="sm"
              variant="outline"
              onClick={async () => {
                await api.toggleFollow(issue.id);
                refreshAll();
              }}
            >
              <Users className="h-4 w-4 text-[#2563EB]" /> Follow ({issue.followers_count})
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={async () => {
                await api.toggleSupport(issue.id);
                refreshAll();
              }}
            >
              <Heart className="h-4 w-4 text-rose-500" /> Support ({issue.support_count})
            </Button>
            <Button
              size="sm"
              variant="ghost"
              onClick={() => navigator.clipboard?.writeText(window.location.href)}
              title="Copy link"
            >
              <Share2 className="h-4 w-4" />
            </Button>
          </div>
        </div>

        <h1 className="mt-3 font-display text-2xl font-extrabold">{issue.title}</h1>
        <p className="mt-2 text-sm text-slate-700 dark:text-slate-200 whitespace-pre-line">{issue.description}</p>

        {issue.location && (
          <p className="mt-4 flex items-center gap-2 text-xs text-slate-500">
            <MapPin className="h-4 w-4 text-[#06B6D4]" />
            {issue.location.address} ({issue.location.ward_area || issue.location.city}) • Reported{" "}
            {formatDateTime(issue.created_at)} by @{issue.reporter_username}
          </p>
        )}
      </Card>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Left 2 Columns */}
        <div className="lg:col-span-2 space-y-6">
          {/* Media Gallery */}
          {issue.media.length > 0 && (
            <Card className="p-5 space-y-3">
              <h3 className="text-base font-bold">Uploaded Photos, Video & Resolution Evidence</h3>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                {issue.media.map((m) => (
                  <div key={m.id} className="overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800">
                    {m.media_type === "VIDEO" ? (
                      <video src={mediaUrl(m.public_url)} controls className="h-48 w-full object-cover" />
                    ) : (
                      <img
                        src={mediaUrl(m.annotated_url || m.public_url)}
                        alt={m.file_name}
                        className="h-48 w-full object-cover"
                      />
                    )}
                    <div className="flex items-center justify-between bg-slate-50 dark:bg-slate-900 px-3 py-1.5 text-[11px]">
                      <span className="font-semibold">{m.media_type.replace(/_/g, " ")}</span>
                      {m.annotated_url && <span className="text-[#2563EB]">AI Annotated</span>}
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          )}

          {/* AI Analysis */}
          <AIAnalysisCard
            aiSummary={issue.ai_summary}
            aiSuggestedCategory={issue.ai_suggested_category}
            keywords={issue.ai_keywords}
            aiResults={issue.ai_results}
            mlPredictions={issue.ml_predictions}
          />

          {/* Citizen Resolution Feedback */}
          {(issue.status === "RESOLVED" || issue.status === "CLOSED") && user && (
            <Card className="p-5 space-y-3 border-emerald-200 dark:border-emerald-900">
              <h3 className="text-base font-bold flex items-center gap-2">
                <Star className="h-4 w-4 text-amber-500" /> Resolution Confirmation & Feedback
              </h3>
              {fbDone ? (
                <p className="text-sm text-[#16A34A]">Thank you! Your feedback has been recorded.</p>
              ) : (
                <>
                  <div className="flex items-center gap-2 text-xs">
                    <span>Rating:</span>
                    {[1, 2, 3, 4, 5].map((n) => (
                      <button
                        key={n}
                        type="button"
                        onClick={() => setFbRating(n)}
                        className={`rounded-lg px-2.5 py-1 font-bold ${
                          fbRating >= n ? "bg-amber-400 text-slate-900" : "bg-slate-100 dark:bg-slate-800"
                        }`}
                      >
                        {n}★
                      </button>
                    ))}
                  </div>
                  <Textarea
                    rows={2}
                    placeholder="Share how the repair looks or why it needs reopening..."
                    value={fbComments}
                    onChange={(e) => setFbComments(e.target.value)}
                  />
                  <div className="flex flex-wrap gap-3">
                    <Button size="sm" onClick={() => handleFeedback(false)}>
                      Confirm Resolved (+Pts)
                    </Button>
                    <Button size="sm" variant="danger" onClick={() => handleFeedback(true)}>
                      Still Unresolved — Request Reopen
                    </Button>
                  </div>
                </>
              )}
            </Card>
          )}

          {/* Community Discussion */}
          <Card className="p-5 space-y-4">
            <h3 className="text-base font-bold flex items-center gap-2">
              <MessageSquare className="h-4 w-4 text-[#2563EB]" /> Community Discussion ({comments.length})
            </h3>
            <div className="space-y-3">
              {comments.map((c: any) => (
                <div
                  key={c.id}
                  className={`rounded-xl p-3 text-sm ${
                    c.is_moderator_announcement
                      ? "border border-blue-300 bg-blue-50/70 dark:border-blue-800 dark:bg-blue-950/30"
                      : "bg-slate-50 dark:bg-slate-900/60"
                  }`}
                >
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-bold">
                      @{c.username}{" "}
                      <span className="ml-1 rounded bg-slate-200 dark:bg-slate-800 px-1.5 py-0.5 text-[10px]">
                        {c.role}
                      </span>
                    </span>
                    <div className="flex items-center gap-2 text-slate-400">
                      <span>{formatDateTime(c.created_at)}</span>
                      <button
                        onClick={async () => {
                          await api.flagComment(c.id);
                          refreshAll();
                        }}
                        title="Flag abusive content"
                        className="hover:text-red-500"
                      >
                        <Flag className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                  <p className="mt-1.5 text-slate-700 dark:text-slate-200">{c.content}</p>
                </div>
              ))}
            </div>

            {user && (
              <form onSubmit={handleComment} className="space-y-2 pt-2">
                <Textarea
                  rows={2}
                  placeholder="Share constructive local context..."
                  value={commentText}
                  onChange={(e) => setCommentText(e.target.value)}
                />
                <Button type="submit" size="sm">Post Comment</Button>
              </form>
            )}
          </Card>
        </div>

        {/* Right Column */}
        <div className="space-y-6">
          {user && (
            <VerificationPanel issueId={issue.id} data={verifData} onSubmitted={refreshAll} />
          )}

          <Card className="p-5 space-y-3">
            <h3 className="text-base font-bold">Progress Timeline</h3>
            <IssueTimeline history={issue.status_history} />
          </Card>

          {issue.location && (
            <IssueMap
              center={[issue.location.latitude, issue.location.longitude]}
              zoom={15}
              height="240px"
              pickedLocation={{ lat: issue.location.latitude, lng: issue.location.longitude }}
              showHotspots={false}
            />
          )}
        </div>
      </div>
    </div>
  );
}
