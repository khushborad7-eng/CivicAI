import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { LayoutGrid, List, Map as MapIcon } from "lucide-react";
import { Button } from "@/components/ui/primitives";
import { EmptyState, LoadingSkeleton, SearchAndFilter } from "@/components/common/BadgesAndStats";
import { IssueCard } from "@/components/issues/IssueCard";
import { IssueTable } from "@/components/issues/IssueTableAndTimeline";
import { IssueMap } from "@/components/maps/IssueMap";
import { api } from "@/services/api";

export function MyIssuesPage({ mineOnly = true }: { mineOnly?: boolean }) {
  const [view, setView] = useState<"cards" | "table" | "map">("cards");
  const [search, setSearch] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");

  const { data: categories = [] } = useQuery({ queryKey: ["categories"], queryFn: api.categories });
  const { data, isLoading } = useQuery({
    queryKey: ["issues-list", mineOnly, search, categoryId, status, priority],
    queryFn: () =>
      api.listIssues({
        mine: mineOnly,
        search: search || undefined,
        category_id: categoryId || undefined,
        status: status || undefined,
        priority: priority || undefined,
        page_size: 30,
      }),
  });

  const issues = data?.items || [];
  const markers = issues
    .filter((i) => i.location)
    .map((i) => ({
      id: i.id,
      reference_code: i.reference_code,
      title: i.title,
      status: i.status,
      priority: i.priority,
      category_id: i.category_id,
      category_name: i.category_name || "General",
      category_color: "#2563EB",
      confirmations_count: i.confirmations_count,
      verification_score: i.verification_score,
      latitude: i.location!.latitude,
      longitude: i.location!.longitude,
      address: i.location!.address,
      ward_area: i.location!.ward_area,
      created_at: i.created_at,
    }));

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-extrabold">
            {mineOnly ? "My Reported Issues" : "Nearby & Community Issues"}
          </h1>
          <p className="text-sm text-slate-500">{data?.total ?? 0} reports found</p>
        </div>
        <div className="flex items-center gap-1.5 rounded-xl border border-slate-200 dark:border-slate-800 p-1">
          <Button size="sm" variant={view === "cards" ? "primary" : "ghost"} onClick={() => setView("cards")}>
            <LayoutGrid className="h-4 w-4" /> Cards
          </Button>
          <Button size="sm" variant={view === "table" ? "primary" : "ghost"} onClick={() => setView("table")}>
            <List className="h-4 w-4" /> Table
          </Button>
          <Button size="sm" variant={view === "map" ? "primary" : "ghost"} onClick={() => setView("map")}>
            <MapIcon className="h-4 w-4" /> Map
          </Button>
        </div>
      </div>

      <SearchAndFilter
        search={search}
        onSearchChange={setSearch}
        categoryId={categoryId}
        onCategoryChange={setCategoryId}
        status={status}
        onStatusChange={setStatus}
        priority={priority}
        onPriorityChange={setPriority}
        categories={categories}
      />

      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : issues.length === 0 ? (
        <EmptyState
          title="No matching issues found"
          description="Try adjusting your filters or submit a new hyperlocal report."
        />
      ) : view === "map" ? (
        <IssueMap markers={markers} height="520px" showHotspots={false} />
      ) : view === "table" ? (
        <IssueTable issues={issues} />
      ) : (
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
          {issues.map((issue) => (
            <IssueCard key={issue.id} issue={issue} />
          ))}
        </div>
      )}
    </div>
  );
}

export function CommunityMapPage() {
  const [categoryId, setCategoryId] = useState("");
  const [priority, setPriority] = useState("");
  const { data: categories = [] } = useQuery({ queryKey: ["categories"], queryFn: api.categories });
  const { data: mapData } = useQuery({
    queryKey: ["portal-map", categoryId, priority],
    queryFn: () => api.mapIssues({ category_id: categoryId || undefined, priority: priority || undefined }),
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-extrabold">Interactive Hyperlocal Map</h1>
          <p className="text-sm text-slate-500">Live issue pins and DBSCAN hotspot clusters</p>
        </div>
        <div className="flex gap-3">
          <select
            className="rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-2 text-sm"
            value={categoryId}
            onChange={(e) => setCategoryId(e.target.value)}
          >
            <option value="">All Categories</option>
            {categories.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>
          <select
            className="rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-2 text-sm"
            value={priority}
            onChange={(e) => setPriority(e.target.value)}
          >
            <option value="">All Priorities</option>
            {["LOW", "MEDIUM", "HIGH", "CRITICAL"].map((p) => (
              <option key={p} value={p}>{p}</option>
            ))}
          </select>
        </div>
      </div>
      <IssueMap markers={mapData?.markers || []} hotspots={mapData?.hotspots || []} height="580px" />
    </div>
  );
}
