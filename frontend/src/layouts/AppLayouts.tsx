import React, { useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Award,
  BarChart3,
  Bot,
  Building2,
  ClipboardCheck,
  FileText,
  LayoutDashboard,
  LogOut,
  Map,
  Menu,
  Moon,
  PlusCircle,
  Settings,
  Shield,
  ShieldAlert,
  Sun,
  Trophy,
  UserCheck,
  Users,
  Wrench,
  X,
} from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { useTheme } from "@/contexts/ThemeContext";
import { NotificationDropdown } from "@/components/common/NotificationDropdown";
import { Button } from "@/components/ui/primitives";

export function TopNavbar({ onMenuClick }: { onMenuClick?: () => void }) {
  const { theme, toggleTheme } = useTheme();
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate("/");
  };

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200/80 dark:border-slate-800 bg-white/90 dark:bg-[#101B35]/90 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
        <div className="flex items-center gap-3">
          {onMenuClick && (
            <button
              onClick={onMenuClick}
              aria-label="Toggle Menu"
              className="rounded-xl p-2 hover:bg-slate-100 dark:hover:bg-slate-800 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
          )}
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#2563EB] to-[#06B6D4] text-white font-extrabold">
              C
            </div>
            <div>
              <span className="font-display text-lg font-extrabold tracking-tight text-[#101B35] dark:text-white">
                CivicAI
              </span>
              <span className="ml-1.5 hidden rounded-md bg-cyan-50 dark:bg-cyan-950 px-1.5 py-0.5 text-[10px] font-bold uppercase text-[#06B6D4] sm:inline">
                Community Hero
              </span>
            </div>
          </Link>
        </div>

        <nav className="hidden items-center gap-6 text-sm font-medium md:flex">
          <Link to="/how-it-works" className="hover:text-[#2563EB]">How It Works</Link>
          <Link to="/map" className="hover:text-[#2563EB]">Live Issue Map</Link>
          <Link to="/community" className="hover:text-[#2563EB]">Community</Link>
          <Link to="/about" className="hover:text-[#2563EB]">About</Link>
        </nav>

        <div className="flex items-center gap-2.5">
          <button
            onClick={toggleTheme}
            aria-label="Toggle color theme"
            className="rounded-xl border border-slate-200 dark:border-slate-700 p-2 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            {theme === "dark" ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4" />}
          </button>

          {user ? (
            <>
              <NotificationDropdown />
              <Link to="/app">
                <Button size="sm" variant="outline">Portal</Button>
              </Link>
              <Button size="sm" variant="ghost" onClick={handleLogout} title="Logout">
                <LogOut className="h-4 w-4" />
              </Button>
            </>
          ) : (
            <>
              <Link to="/login">
                <Button size="sm" variant="outline">Sign In</Button>
              </Link>
              <Link to="/register">
                <Button size="sm">Report Issue</Button>
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}

export function PublicLayout() {
  return (
    <div className="min-h-screen flex flex-col">
      <TopNavbar />
      <main className="flex-1">
        <Outlet />
      </main>
      <footer className="border-t border-slate-200 dark:border-slate-800 bg-[#101B35] text-slate-300">
        <div className="mx-auto grid max-w-7xl grid-cols-1 gap-8 px-6 py-12 md:grid-cols-4">
          <div>
            <h4 className="font-display text-lg font-bold text-white">CivicAI – Community Hero</h4>
            <p className="mt-2 text-xs text-slate-400">
              Hyperlocal civic problem detection, auditable community verification, and transparent resolution tracking.
            </p>
          </div>
          <div>
            <h5 className="text-xs font-bold uppercase tracking-wider text-white">Platform</h5>
            <ul className="mt-3 space-y-2 text-xs">
              <li><Link to="/map" className="hover:text-white">Interactive Issue Map</Link></li>
              <li><Link to="/how-it-works" className="hover:text-white">How Verification Works</Link></li>
              <li><Link to="/community" className="hover:text-white">Public Feed & Leaderboard</Link></li>
            </ul>
          </div>
          <div>
            <h5 className="text-xs font-bold uppercase tracking-wider text-white">Portals</h5>
            <ul className="mt-3 space-y-2 text-xs">
              <li><Link to="/login" className="hover:text-white">Citizen Portal</Link></li>
              <li><Link to="/login" className="hover:text-white">Moderator & Admin Portal</Link></li>
              <li><Link to="/login" className="hover:text-white">Department Staff Portal</Link></li>
            </ul>
          </div>
          <div>
            <h5 className="text-xs font-bold uppercase tracking-wider text-white">Transparency & AI Safety</h5>
            <p className="mt-3 text-xs text-slate-400">
              Built with FastAPI, PostGIS, Scikit-learn, YOLOv8 modular vision, and human-in-the-loop governance.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}

interface NavItem {
  to: string;
  label: string;
  icon: any;
  roles?: string[];
}

const SIDEBAR_ITEMS: NavItem[] = [
  { to: "/app", label: "Dashboard", icon: LayoutDashboard },
  { to: "/app/report", label: "Report Problem", icon: PlusCircle },
  { to: "/app/my-issues", label: "My Reports", icon: FileText },
  { to: "/app/nearby", label: "Nearby & Feed", icon: Users },
  { to: "/app/map", label: "Interactive Map", icon: Map },
  { to: "/app/ai-chat", label: "CivicAI Assistant", icon: Bot },
  { to: "/app/impact", label: "Impact Dashboard", icon: BarChart3 },
  { to: "/app/leaderboard", label: "Leaderboard", icon: Trophy },
  { to: "/app/achievements", label: "Achievements", icon: Award },
  { to: "/app/profile", label: "Profile & Prefs", icon: Settings },
  { to: "/app/moderator", label: "Moderator Desk", icon: Shield, roles: ["COMMUNITY_MODERATOR", "ADMINISTRATOR"] },
  { to: "/app/admin", label: "Admin Console", icon: ShieldAlert, roles: ["ADMINISTRATOR"] },
  { to: "/app/admin/users", label: "Users & Roles", icon: UserCheck, roles: ["ADMINISTRATOR"] },
  { to: "/app/admin/departments", label: "Departments", icon: Building2, roles: ["ADMINISTRATOR"] },
  { to: "/app/admin/ai-insights", label: "AI & ML Insights", icon: ClipboardCheck, roles: ["ADMINISTRATOR", "COMMUNITY_MODERATOR"] },
  { to: "/app/staff", label: "Staff Work Queue", icon: Wrench, roles: ["DEPARTMENT_STAFF", "ADMINISTRATOR"] },
];

export function DashboardLayout() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { user } = useAuth();

  const visibleItems = SIDEBAR_ITEMS.filter(
    (item) => !item.roles || (user && item.roles.includes(user.role))
  );

  const navContent = (
    <div className="flex h-full flex-col justify-between p-4">
      <div className="space-y-1">
        <div className="mb-4 rounded-xl bg-slate-100 dark:bg-slate-800/70 p-3">
          <p className="text-xs font-semibold text-slate-500 uppercase">{user?.role?.replace(/_/g, " ")}</p>
          <p className="text-sm font-bold truncate">{user?.profile?.full_name || user?.username}</p>
        </div>
        {visibleItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/app" || item.to === "/app/admin"}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium transition ${
                  isActive
                    ? "bg-[#2563EB] text-white shadow-sm"
                    : "text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex flex-col">
      <TopNavbar onMenuClick={() => setMobileOpen((o) => !o)} />
      <div className="mx-auto flex w-full max-w-7xl flex-1">
        <aside className="hidden w-64 shrink-0 border-r border-slate-200/80 dark:border-slate-800 bg-white dark:bg-[#0F172A] lg:block">
          {navContent}
        </aside>

        {mobileOpen && (
          <div className="fixed inset-0 z-40 flex lg:hidden">
            <div className="fixed inset-0 bg-black/40" onClick={() => setMobileOpen(false)} />
            <aside className="relative z-50 w-64 bg-white dark:bg-[#0F172A] shadow-xl">
              <button
                onClick={() => setMobileOpen(false)}
                className="absolute right-3 top-3 rounded-lg p-1"
              >
                <X className="h-5 w-5" />
              </button>
              {navContent}
            </aside>
          </div>
        )}

        <main className="flex-1 p-4 sm:p-6 lg:p-8 overflow-x-hidden">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
