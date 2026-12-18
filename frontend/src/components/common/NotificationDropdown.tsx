import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, CheckCheck } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "@/services/api";
import { formatDateTime } from "@/utils/cn";

export function NotificationDropdown() {
  const [open, setOpen] = useState(false);
  const qc = useQueryClient();
  const { data } = useQuery({
    queryKey: ["notifications-dropdown"],
    queryFn: () => api.notifications(false),
    refetchInterval: 20000,
  });

  const unread = data?.unread_count ?? 0;
  const items = data?.items ?? [];

  const handleMarkAll = async () => {
    await api.markAllRead();
    qc.invalidateQueries({ queryKey: ["notifications-dropdown"] });
  };

  return (
    <div className="relative">
      <button
        onClick={() => setOpen((o) => !o)}
        aria-label="Notifications"
        className="relative rounded-xl border border-slate-200 dark:border-slate-700 p-2 hover:bg-slate-100 dark:hover:bg-slate-800"
      >
        <Bell className="h-5 w-5" />
        {unread > 0 && (
          <span className="absolute -right-1 -top-1 flex h-5 min-w-5 items-center justify-center rounded-full bg-[#DC2626] px-1 text-[10px] font-bold text-white">
            {unread}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 z-50 mt-2 w-80 rounded-2xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#111A2E] p-3 shadow-xl">
          <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-2">
            <span className="text-sm font-semibold">Notifications</span>
            <button
              onClick={handleMarkAll}
              className="inline-flex items-center gap-1 text-xs text-[#2563EB] hover:underline"
            >
              <CheckCheck className="h-3.5 w-3.5" /> Mark all read
            </button>
          </div>
          <div className="mt-2 max-h-72 space-y-2 overflow-y-auto">
            {items.length === 0 ? (
              <p className="py-6 text-center text-xs text-slate-500">No notifications yet.</p>
            ) : (
              items.slice(0, 8).map((n: any) => (
                <div
                  key={n.id}
                  className={`rounded-xl p-2.5 text-xs ${
                    n.is_read
                      ? "bg-slate-50 dark:bg-slate-900/50"
                      : "bg-blue-50/70 dark:bg-blue-950/40 border border-blue-200/60 dark:border-blue-800"
                  }`}
                >
                  <p className="font-semibold text-slate-900 dark:text-white">{n.title}</p>
                  <p className="mt-0.5 text-slate-600 dark:text-slate-300">{n.message}</p>
                  <p className="mt-1 text-[10px] text-slate-400">{formatDateTime(n.created_at)}</p>
                </div>
              ))
            )}
          </div>
          <Link
            to="/app/notifications"
            onClick={() => setOpen(false)}
            className="mt-2 block rounded-xl bg-slate-100 dark:bg-slate-800 py-1.5 text-center text-xs font-medium hover:bg-slate-200 dark:hover:bg-slate-700"
          >
            View All Notifications
          </Link>
        </div>
      )}
    </div>
  );
}
