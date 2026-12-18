import React from "react";
import { motion } from "framer-motion";
import type { LucideIcon } from "lucide-react";
import { cn } from "@/utils/cn";

export function StatCard({
  title,
  value,
  subtitle,
  icon: Icon,
  accentColor = "text-[#2563EB] bg-blue-50 dark:bg-blue-950/60",
}: {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: LucideIcon;
  accentColor?: string;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-[#111A2E] p-5 shadow-sm"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
            {title}
          </p>
          <p className="mt-2 text-2xl font-bold text-[#101B35] dark:text-white">{value}</p>
          {subtitle && (
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{subtitle}</p>
          )}
        </div>
        <div className={cn("rounded-xl p-2.5", accentColor)}>
          <Icon className="h-5 w-5" />
        </div>
      </div>
    </motion.div>
  );
}

const PRIORITY_STYLES: Record<string, string> = {
  LOW: "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300",
  MEDIUM: "bg-cyan-50 text-cyan-700 dark:bg-cyan-950 dark:text-cyan-300",
  HIGH: "bg-amber-50 text-amber-700 dark:bg-amber-950 dark:text-amber-300",
  CRITICAL: "bg-red-50 text-red-700 dark:bg-red-950 dark:text-red-300",
};

export function PriorityBadge({ priority }: { priority: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold",
        PRIORITY_STYLES[priority] || PRIORITY_STYLES.MEDIUM
      )}
    >
      {priority}
    </span>
  );
}

const STATUS_STYLES: Record<string, string> = {
  SUBMITTED: "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300",
  AI_ANALYSIS: "bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300",
  COMMUNITY_VERIFICATION: "bg-cyan-50 text-cyan-700 dark:bg-cyan-950 dark:text-cyan-300",
  PENDING_REVIEW: "bg-amber-50 text-amber-700 dark:bg-amber-950 dark:text-amber-300",
  VERIFIED: "bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-blue-300",
  ASSIGNED: "bg-violet-50 text-violet-700 dark:bg-violet-950 dark:text-violet-300",
  IN_PROGRESS: "bg-orange-50 text-orange-700 dark:bg-orange-950 dark:text-orange-300",
  RESOLVED: "bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300",
  CLOSED: "bg-green-100 text-green-800 dark:bg-green-950 dark:text-green-300",
  REJECTED: "bg-red-50 text-red-700 dark:bg-red-950 dark:text-red-300",
  REOPENED: "bg-rose-50 text-rose-700 dark:bg-rose-950 dark:text-rose-300",
  DUPLICATE_LINKED: "bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300",
};

export {
  ConfirmationDialog,
  EmptyState,
  ErrorBoundary,
  LoadingSkeleton,
  SearchAndFilter,
} from "./UtilityComponents";

export function StatusBadge({ status }: { status: string }) {

  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold",
        STATUS_STYLES[status] || STATUS_STYLES.SUBMITTED
      )}
    >
      {status.replace(/_/g, " ")}
    </span>
  );
}
