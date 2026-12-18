import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { CheckCircle2, Sparkles, UploadCloud, Wrench } from "lucide-react";
import { Button, Card, Select, Textarea } from "@/components/ui/primitives";
import { LoadingSkeleton, PriorityBadge, StatusBadge } from "@/components/common/BadgesAndStats";
import { ImageUploader } from "@/components/issues/MediaUploaders";
import { api } from "@/services/api";

export function StaffDashboard() {
  const qc = useQueryClient();
  const { data: issues = [], isLoading } = useQuery({
    queryKey: ["staff-assigned-issues"],
    queryFn: api.staffAssignedIssues,
  });

  const [activeId, setActiveId] = useState<string | null>(null);
  const [nextStatus, setNextStatus] = useState("IN_PROGRESS");
  const [notes, setNotes] = useState("");
  const [evidenceFiles, setEvidenceFiles] = useState<File[]>([]);
  const [aiInstructions, setAiInstructions] = useState<Record<string, any>>({});
  const [error, setError] = useState("");

  if (isLoading) return <LoadingSkeleton rows={4} />;

  const handleUpdate = async (issueId: string) => {
    setError("");
    try {
      for (const f of evidenceFiles) {
        await api.uploadMedia(issueId, f, "AFTER_IMAGE", false);
      }
      await api.staffUpdateProgress(issueId, {
        status: nextStatus,
        progress_notes: notes,
        completion_summary: nextStatus === "RESOLVED" ? notes : undefined,
      });
      setActiveId(null);
      setNotes("");
      setEvidenceFiles([]);
      qc.invalidateQueries({ queryKey: ["staff-assigned-issues"] });
    } catch (err: any) {
      setError(err.message || "Update failed");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-extrabold flex items-center gap-2">
          <Wrench className="h-6 w-6 text-[#2563EB]" /> Department & Resolution Staff Portal
        </h1>
        <p className="text-sm text-slate-500">
          Review assigned work orders, generate AI field instructions, and upload before/after resolution evidence.
        </p>
      </div>

      <div className="space-y-4">
        {issues.map((issue: any) => (
          <Card key={issue.id} className="p-5 space-y-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <Link to={`/app/issues/${issue.id}`} className="font-mono text-xs font-bold text-[#2563EB] hover:underline">
                    {issue.reference_code}
                  </Link>
                  <PriorityBadge priority={issue.priority} />
                  <StatusBadge status={issue.status} />
                </div>
                <h3 className="mt-1 text-base font-bold">{issue.title}</h3>
                <p className="text-xs text-slate-500">
                  {issue.category_name} • {issue.address} ({issue.ward_area})
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  onClick={async () => {
                    const res = await api.resolutionAssist(issue.id);
                    setAiInstructions((prev) => ({ ...prev, [issue.id]: res }));
                  }}
                >
                  <Sparkles className="h-4 w-4 text-[#06B6D4]" /> AI Work Instructions
                </Button>
                <Button
                  size="sm"
                  onClick={() => {
                    setActiveId(activeId === issue.id ? null : issue.id);
                    setError("");
                  }}
                >
                  Update Progress
                </Button>
              </div>
            </div>

            {aiInstructions[issue.id] && (
              <div className="rounded-xl bg-cyan-50/70 dark:bg-cyan-950/30 p-3 text-xs space-y-1">
                <p className="font-bold text-[#06B6D4]">Recommended Field Checklist:</p>
                <p className="whitespace-pre-line">{aiInstructions[issue.id].work_instructions_text}</p>
              </div>
            )}

            {activeId === issue.id && (
              <div className="space-y-4 border-t border-slate-100 dark:border-slate-800 pt-4">
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-xs font-semibold">Next Status</label>
                    <Select value={nextStatus} onChange={(e) => setNextStatus(e.target.value)}>
                      <option value="IN_PROGRESS">IN_PROGRESS</option>
                      <option value="RESOLVED">RESOLVED (Requires After-Photo Evidence)</option>
                    </Select>
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold">Work / Completion Notes</label>
                    <Textarea
                      rows={2}
                      placeholder="Describe repair work performed..."
                      value={notes}
                      onChange={(e) => setNotes(e.target.value)}
                    />
                  </div>
                </div>

                <ImageUploader
                  files={evidenceFiles}
                  onChange={setEvidenceFiles}
                  label="Upload Before/After Resolution Evidence Photos"
                />

                {error && <p className="text-xs font-medium text-[#DC2626]">{error}</p>}

                <Button onClick={() => handleUpdate(issue.id)}>
                  <CheckCircle2 className="h-4 w-4" /> Save Progress & Evidence
                </Button>
              </div>
            )}
          </Card>
        ))}

        {issues.length === 0 && (
          <Card className="p-8 text-center text-sm text-slate-500">
            No issues are currently assigned to your department queue.
          </Card>
        )}
      </div>
    </div>
  );
}
