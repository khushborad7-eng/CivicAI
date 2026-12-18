import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import {
  ArrowRight,
  Brain,
  Camera,
  CheckCircle2,
  Cpu,
  MapPin,
  ShieldCheck,
  Sparkles,
  Trophy,
  Users,
} from "lucide-react";
import { Button, Card } from "@/components/ui/primitives";
import { StatCard } from "@/components/common/BadgesAndStats";
import { IssueMap } from "@/components/maps/IssueMap";
import { LeaderboardTable } from "@/components/gamification/GamificationWidgets";
import { api } from "@/services/api";

export function LandingPage() {
  const { data: impact } = useQuery({
    queryKey: ["public-impact"],
    queryFn: () => api.impactDashboard(),
  });
  const { data: mapData } = useQuery({
    queryKey: ["public-map"],
    queryFn: () => api.mapIssues(),
  });
  const { data: categories = [] } = useQuery({
    queryKey: ["categories"],
    queryFn: () => api.categories(),
  });
  const { data: leaderboard } = useQuery({
    queryKey: ["public-leaderboard"],
    queryFn: () => api.leaderboard("all_time"),
  });

  const kpis = impact?.kpis || {
    total_issues: 0,
    verified_issues: 0,
    resolved_issues: 0,
    active_contributors: 0,
  };

  return (
    <div className="space-y-20 pb-20">
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-[#101B35] text-white">
        <div className="mx-auto grid max-w-7xl grid-cols-1 items-center gap-12 px-6 py-20 lg:grid-cols-2">
          <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.45 }}>
            <span className="inline-flex items-center gap-2 rounded-full border border-cyan-400/30 bg-cyan-500/10 px-3.5 py-1 text-xs font-semibold text-[#06B6D4]">
              <Sparkles className="h-3.5 w-3.5" /> AI-Powered Hyperlocal Civic Intelligence
            </span>
            <h1 className="mt-5 font-display text-4xl font-extrabold leading-tight sm:text-5xl">
              Turn Neighborhood Problems Into Verified Civic Action.
            </h1>
            <p className="mt-4 max-w-xl text-base text-slate-300">
              CivicAI – Community Hero empowers citizens to report potholes, sanitation gaps, water leaks, and safety hazards with AI vision & NLP triage, neighbor verification, and transparent departmental resolution tracking.
            </p>
            <div className="mt-8 flex flex-wrap gap-4">
              <Link to="/app/report">
                <Button size="lg">
                  Report an Issue <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link to="/map">
                <Button size="lg" variant="outline" className="border-slate-600 bg-transparent text-white hover:bg-slate-800">
                  Explore Live Issue Map
                </Button>
              </Link>
            </div>
          </motion.div>

          <motion.div initial={{ opacity: 0, scale: 0.97 }} animate={{ opacity: 1, scale: 1 }} transition={{ duration: 0.45 }}>
            <Card className="border-slate-700 bg-slate-900/80 p-5 text-white">
              <p className="text-xs font-bold uppercase tracking-wider text-[#06B6D4]">
                Live Platform Telemetry (Database-Backed)
              </p>
              <div className="mt-4 grid grid-cols-2 gap-4">
                <div className="rounded-xl bg-white/5 p-4">
                  <p className="text-xs text-slate-400">Issues Tracked</p>
                  <p className="mt-1 text-3xl font-extrabold">{kpis.total_issues}</p>
                </div>
                <div className="rounded-xl bg-white/5 p-4">
                  <p className="text-xs text-slate-400">Community Verified</p>
                  <p className="mt-1 text-3xl font-extrabold text-[#06B6D4]">{kpis.verified_issues}</p>
                </div>
                <div className="rounded-xl bg-white/5 p-4">
                  <p className="text-xs text-slate-400">Resolved With Evidence</p>
                  <p className="mt-1 text-3xl font-extrabold text-[#16A34A]">{kpis.resolved_issues}</p>
                </div>
                <div className="rounded-xl bg-white/5 p-4">
                  <p className="text-xs text-slate-400">Active Contributors</p>
                  <p className="mt-1 text-3xl font-extrabold text-amber-400">{kpis.active_contributors}</p>
                </div>
              </div>
            </Card>
          </motion.div>
        </div>
      </section>

      {/* How CivicAI Works */}
      <section className="mx-auto max-w-7xl px-6">
        <div className="text-center">
          <h2 className="font-display text-3xl font-extrabold">How CivicAI Works</h2>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
            A transparent 4-stage pipeline combining citizens, AI automation, and municipal teams.
          </p>
        </div>
        <div className="mt-10 grid grid-cols-1 gap-6 md:grid-cols-4">
          {[
            { icon: Camera, title: "1. Smart Reporting", desc: "Upload photos/videos, drop a GPS pin, and get instant AI category & duplicate checks." },
            { icon: Users, title: "2. Neighbor Verification", desc: "Nearby citizens validate severity and status with anti-abuse safeguards." },
            { icon: Building2Placeholder, title: "3. Department Dispatch", desc: "Verified issues route to municipal teams with AI-assisted work instructions." },
            { icon: ShieldCheck, title: "4. Proof & Recognition", desc: "Before/after evidence closes the loop while citizens earn badges & trust points." },
          ].map((step, i) => (
            <Card key={i} className="p-6">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-50 dark:bg-blue-950 text-[#2563EB]">
                <step.icon className="h-5 w-5" />
              </div>
              <h3 className="mt-4 text-base font-bold">{step.title}</h3>
              <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-300">{step.desc}</p>
            </Card>
          ))}
        </div>
      </section>

      {/* Issue Categories */}
      <section className="mx-auto max-w-7xl px-6">
        <h2 className="font-display text-2xl font-extrabold">Supported Civic Categories</h2>
        <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {categories.map((c) => (
            <Card key={c.id} className="p-5">
              <div className="flex items-center justify-between">
                <span className="h-3 w-3 rounded-full" style={{ backgroundColor: c.color }} />
                <span className="text-[11px] font-semibold uppercase text-slate-400">{c.default_priority}</span>
              </div>
              <h3 className="mt-3 text-base font-bold">{c.name}</h3>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{c.description}</p>
            </Card>
          ))}
        </div>
      </section>

      {/* Interactive Map Preview */}
      <section className="mx-auto max-w-7xl px-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="font-display text-2xl font-extrabold">Live Hyperlocal Issue Map</h2>
            <p className="text-sm text-slate-500">Real-time markers & DBSCAN complaint hotspot clusters</p>
          </div>
          <Link to="/map">
            <Button variant="outline" size="sm">Open Fullscreen Map</Button>
          </Link>
        </div>
        <IssueMap
          markers={mapData?.markers || []}
          hotspots={mapData?.hotspots || []}
          height="400px"
        />
      </section>

      {/* AI Technology Explanation */}
      <section className="mx-auto max-w-7xl px-6">
        <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
          <Card className="p-6">
            <Cpu className="h-6 w-6 text-[#2563EB]" />
            <h3 className="mt-3 text-base font-bold">Computer Vision & FFmpeg</h3>
            <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-300">
              Modular YOLOv8 image detection & FFmpeg frame sampling with honest Demo Mode fallback when custom weights are not mounted.
            </p>
          </Card>
          <Card className="p-6">
            <Brain className="h-6 w-6 text-[#06B6D4]" />
            <h3 className="mt-3 text-base font-bold">Multilingual NLP & Duplicate Fusion</h3>
            <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-300">
              English, Hindi & Gujarati understanding paired with Sentence Transformer + geographic radius similarity matching.
            </p>
          </Card>
          <Card className="p-6">
            <CheckCircle2 className="h-6 w-6 text-[#16A34A]" />
            <h3 className="mt-3 text-base font-bold">Scikit-learn Predictive Insights</h3>
            <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-300">
              Priority scoring, uncertain resolution windows, recurring ward predictions, and hotspot clustering with transparent metrics.
            </p>
          </Card>
        </div>
      </section>

      {/* Leaderboard Preview & Testimonials */}
      <section className="mx-auto grid max-w-7xl grid-cols-1 gap-8 px-6 lg:grid-cols-2">
        <div>
          <div className="mb-4 flex items-center justify-between">
            <h2 className="font-display text-2xl font-extrabold flex items-center gap-2">
              <Trophy className="h-6 w-6 text-amber-500" /> Top Community Heroes
            </h2>
            <Link to="/community" className="text-sm font-semibold text-[#2563EB] hover:underline">
              See All
            </Link>
          </div>
          <LeaderboardTable entries={(leaderboard?.entries || []).slice(0, 5)} />
        </div>

        <div className="space-y-4">
          <h2 className="font-display text-2xl font-extrabold">Community Voices</h2>
          {[
            {
              quote: "Instead of sending emails into a black hole, neighbors confirmed the flooded pipe in 2 hours and we watched the repair timeline live.",
              author: "Aarav Patel, Navrangpura Resident",
            },
            {
              quote: "Before-and-after photographic proof builds real civic trust between residents and municipal maintenance teams.",
              author: "Kavya Mehta, Community Moderator",
            },
          ].map((t, i) => (
            <Card key={i} className="p-5">
              <p className="text-sm italic text-slate-700 dark:text-slate-200">"{t.quote}"</p>
              <p className="mt-3 text-xs font-bold text-[#2563EB]">— {t.author}</p>
            </Card>
          ))}
        </div>
      </section>
    </div>
  );
}

function Building2Placeholder(props: any) {
  return <MapPin {...props} />;
}
