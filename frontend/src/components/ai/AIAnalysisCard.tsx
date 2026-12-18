import { Cpu, Sparkles } from "lucide-react";
import { Card } from "@/components/ui/primitives";

export function AIAnalysisCard({
  aiSummary,
  aiSuggestedCategory,
  keywords = [],
  aiResults = [],
  mlPredictions = [],
}: {
  aiSummary?: string | null;
  aiSuggestedCategory?: string | null;
  keywords?: string[];
  aiResults?: any[];
  mlPredictions?: any[];
}) {
  const prioPred = mlPredictions.find((p) => p.prediction_type === "priority");
  const etaPred = mlPredictions.find((p) => p.prediction_type === "resolution_time");
  const cvRes = aiResults.find((r) => r.analysis_type === "image_cv" || r.analysis_type === "video_cv");

  return (
    <Card className="p-5 space-y-4 border-blue-200/70 dark:border-blue-900/50">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="rounded-xl bg-blue-50 dark:bg-blue-950 p-2 text-[#2563EB]">
            <Sparkles className="h-4 w-4" />
          </div>
          <div>
            <h3 className="text-sm font-bold">CivicAI Intelligence Summary</h3>
            <p className="text-xs text-slate-500">NLP triage, CV inspection & ML predictions</p>
          </div>
        </div>
        {cvRes?.is_demo_fallback && (
          <span className="rounded-full bg-amber-100 dark:bg-amber-950 px-2.5 py-0.5 text-[11px] font-semibold text-amber-800 dark:text-amber-300">
            CV Demo Mode
          </span>
        )}
      </div>

      {aiSummary && (
        <div className="rounded-xl bg-slate-50 dark:bg-slate-900/60 p-3 text-xs text-slate-700 dark:text-slate-200">
          {aiSummary}
        </div>
      )}

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 text-xs">
        {aiSuggestedCategory && (
          <div className="rounded-xl border border-slate-100 dark:border-slate-800 p-3">
            <p className="text-slate-500">AI Suggested Category</p>
            <p className="mt-0.5 font-semibold">{aiSuggestedCategory}</p>
          </div>
        )}
        {prioPred && (
          <div className="rounded-xl border border-slate-100 dark:border-slate-800 p-3">
            <p className="text-slate-500">ML Priority Prediction</p>
            <p className="mt-0.5 font-semibold">
              {prioPred.predicted_label} ({Math.round((prioPred.confidence || 0) * 100)}% conf.)
            </p>
          </div>
        )}
        {etaPred && (
          <div className="sm:col-span-2 rounded-xl border border-slate-100 dark:border-slate-800 p-3">
            <p className="text-slate-500">Estimated Resolution Window</p>
            <p className="mt-0.5 font-semibold">
              ~{Math.round(etaPred.predicted_value || 48)} hrs (range: {etaPred.uncertainty_range})
            </p>
            <p className="mt-1 text-[11px] text-slate-400">{etaPred.disclaimer}</p>
          </div>
        )}
      </div>

      {keywords.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {keywords.map((kw) => (
            <span
              key={kw}
              className="rounded-full bg-cyan-50 dark:bg-cyan-950/60 px-2.5 py-0.5 text-[11px] font-medium text-cyan-700 dark:text-cyan-300"
            >
              #{kw}
            </span>
          ))}
        </div>
      )}

      {cvRes && (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 p-3 text-xs">
          <div className="flex items-center gap-1.5 font-semibold">
            <Cpu className="h-3.5 w-3.5 text-[#06B6D4]" /> Vision Pipeline Output
          </div>
          <p className="mt-1 text-slate-600 dark:text-slate-300">{cvRes.summary}</p>
        </div>
      )}
    </Card>
  );
}
