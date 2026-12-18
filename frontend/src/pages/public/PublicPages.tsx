import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { CheckCircle2, Cpu, Shield, Users } from "lucide-react";
import { Button, Card, Input, Select } from "@/components/ui/primitives";
import { IssueCard } from "@/components/issues/IssueCard";
import { IssueMap } from "@/components/maps/IssueMap";
import { LeaderboardTable } from "@/components/gamification/GamificationWidgets";
import { api } from "@/services/api";

export function AboutPage() {
  return (
    <div className="mx-auto max-w-5xl space-y-8 px-6 py-12">
      <h1 className="font-display text-3xl font-extrabold">About CivicAI – Community Hero</h1>
      <p className="text-base text-slate-600 dark:text-slate-300">
        CivicAI bridges citizens, community moderators, and municipal resolution staff through transparent, verifiable hyperlocal problem tracking.
      </p>
      <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
        <Card className="p-6">
          <Users className="h-6 w-6 text-[#2563EB]" />
          <h3 className="mt-3 font-bold">Community-First</h3>
          <p className="mt-1 text-sm text-slate-500">Every report stays attributed to citizens, strengthened by neighbor confirmations.</p>
        </Card>
        <Card className="p-6">
          <Cpu className="h-6 w-6 text-[#06B6D4]" />
          <h3 className="mt-3 font-bold">Responsible AI</h3>
          <p className="mt-1 text-sm text-slate-500">AI assists triage, duplicate detection, and analytics while human reviewers govern official actions.</p>
        </Card>
        <Card className="p-6">
          <Shield className="h-6 w-6 text-[#16A34A]" />
          <h3 className="mt-3 font-bold">Evidence-Backed Closure</h3>
          <p className="mt-1 text-sm text-slate-500">Departments upload after-repair photographs and citizens can rate or request reopening.</p>
        </Card>
      </div>
    </div>
  );
}

export function HowItWorksPage() {
  const steps = [
    { title: "Submit & Auto-Triage", detail: "Attach photos/videos and GPS coordinates. NLP analyzes English, Hindi, or Gujarati descriptions to suggest categories and detect duplicates." },
    { title: "Community Verification", detail: "Nearby residents confirm if the issue exists, has worsened, or appears resolved. Rate limits and 1-vote-per-user safeguards prevent manipulation." },
    { title: "Department Assignment", detail: "Moderators and administrators verify reports and assign them to municipal departments with work instructions." },
    { title: "Resolution Evidence & Feedback", detail: "Field staff upload before/after photos before marking an issue resolved, followed by citizen confirmation and points/badges." },
  ];
  return (
    <div className="mx-auto max-w-4xl space-y-6 px-6 py-12">
      <h1 className="font-display text-3xl font-extrabold">How CivicAI Verification & Resolution Works</h1>
      <div className="space-y-4">
        {steps.map((s, idx) => (
          <Card key={idx} className="flex items-start gap-4 p-6">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#2563EB] text-sm font-bold text-white">
              {idx + 1}
            </div>
            <div>
              <h3 className="font-bold">{s.title}</h3>
              <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{s.detail}</p>
            </div>
          </Card>
        ))}
      </div>
      <Link to="/register">
        <Button className="mt-4">Join CivicAI Today</Button>
      </Link>
    </div>
  );
}

export function CommunityPage() {
  const { data: issuesData } = useQuery({
    queryKey: ["public-community-issues"],
    queryFn: () => api.listIssues({ page_size: 9 }),
  });
  const { data: lb } = useQuery({
    queryKey: ["public-lb-full"],
    queryFn: () => api.leaderboard("all_time"),
  });

  return (
    <div className="mx-auto max-w-7xl space-y-10 px-6 py-10">
      <div>
        <h1 className="font-display text-3xl font-extrabold">Community Feed & Contributors</h1>
        <p className="text-sm text-slate-500">Explore public civic issues and top neighborhood contributors.</p>
      </div>
      <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
        {(issuesData?.items || []).map((issue) => (
          <IssueCard key={issue.id} issue={issue} linkPrefix="/app/issues" />
        ))}
      </div>
      <div>
        <h2 className="mb-4 font-display text-2xl font-bold">Citizen Leaderboard</h2>
        <LeaderboardTable entries={lb?.entries || []} />
      </div>
    </div>
  );
}

export function PublicIssueMapPage() {
  const [categoryId, setCategoryId] = useState("");
  const [priority, setPriority] = useState("");
  const [search, setSearch] = useState("");

  const { data: categories = [] } = useQuery({ queryKey: ["categories"], queryFn: api.categories });
  const { data: mapData } = useQuery({
    queryKey: ["public-map-full", categoryId, priority, search],
    queryFn: () => api.mapIssues({ category_id: categoryId || undefined, priority: priority || undefined, search: search || undefined }),
  });

  return (
    <div className="mx-auto max-w-7xl space-y-5 px-6 py-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-extrabold">Public Civic Issue Map</h1>
          <p className="text-sm text-slate-500">Showing {mapData?.total ?? 0} verified & public civic markers (privacy-safe)</p>
        </div>
        <Link to="/app/report">
          <Button>Report Problem Here</Button>
        </Link>
      </div>

      <Card className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-3">
        <Input placeholder="Search road, ward, or keyword..." value={search} onChange={(e) => setSearch(e.target.value)} />
        <Select value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
          <option value="">All Categories</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>{c.name}</option>
          ))}
        </Select>
        <Select value={priority} onChange={(e) => setPriority(e.target.value)}>
          <option value="">All Priorities</option>
          {["LOW", "MEDIUM", "HIGH", "CRITICAL"].map((p) => (
            <option key={p} value={p}>{p}</option>
          ))}
        </Select>
      </Card>

      <IssueMap markers={mapData?.markers || []} hotspots={mapData?.hotspots || []} height="560px" />
    </div>
  );
}
