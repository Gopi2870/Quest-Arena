import { useEffect, useState } from "react";
import { Link, Outlet, useLocation } from "react-router-dom";
import { apiRequest } from "../api/client";
import {
  Trophy,
  Swords,
  Award,
  Users,
  Building2,
  CreditCard,
  Sparkles,
  LogOut,
  LayoutDashboard,
  Radio,
  Bell,
  Settings,
  ClipboardCheck,
  FolderKanban,
  GraduationCap,
  ShieldAlert,
  BarChart3,
  Webhook,
  BookOpen,
  Crown,
  BookMarked,
  Handshake,
  Code2,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { ErrorBoundary } from "./ui/ErrorBoundary";

const navItems = [
  { to: "/", label: "Command Deck", icon: LayoutDashboard },
  { to: "/arena", label: "Live Arena", icon: Radio, live: true },
  { to: "/challenges", label: "Quests", icon: Swords },
  { to: "/aptitude", label: "Aptitude", icon: Sparkles },
  { to: "/question-bank", label: "Question Bank", icon: BookOpen },
  { to: "/organizer", label: "Organizer", icon: FolderKanban },
  { to: "/evaluator", label: "Evaluator", icon: ClipboardCheck },
  { to: "/leaderboard", label: "Hall of Fame", icon: Trophy },
  { to: "/seasons", label: "Seasons", icon: Crown },
  { to: "/tournaments", label: "Tournaments", icon: Award },
  { to: "/teams", label: "Squads", icon: Users },
  { to: "/study-rooms", label: "Study Rooms", icon: BookMarked },
  { to: "/mentorship", label: "Mentorship", icon: Handshake },
  { to: "/playground", label: "Playground", icon: Code2 },
  { to: "/organizations", label: "Guilds", icon: Building2 },
  { to: "/billing", label: "Arena Pass", icon: CreditCard },
  { to: "/ai", label: "Coach", icon: Sparkles },
  { to: "/notifications", label: "Alerts", icon: Bell },
  { to: "/portfolio", label: "Portfolio", icon: GraduationCap },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/developer", label: "Webhooks", icon: Webhook },
  { to: "/settings", label: "Settings", icon: Settings },
  { to: "/admin", label: "Admin", icon: ShieldAlert },
];

export function Layout() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const [unreadCount, setUnreadCount] = useState(0);
  const xpProgress = user ? Math.min(100, Math.round(((user.xp % 500) / 500) * 100)) : 0;

  useEffect(() => {
    if (!user) {
      setUnreadCount(0);
      return;
    }
    apiRequest<{ unread_count?: number; items?: Array<{ is_read: boolean }> } | Array<{ is_read: boolean }>>(
      "/notifications"
    )
      .then((res) => {
        if (Array.isArray(res)) {
          setUnreadCount(res.filter((n) => !n.is_read).length);
        } else if (typeof res.unread_count === "number") {
          setUnreadCount(res.unread_count);
        } else if (Array.isArray(res.items)) {
          setUnreadCount(res.items.filter((n) => !n.is_read).length);
        }
      })
      .catch(() => {});
  }, [user, location.pathname]);

  return (
    <div className="min-h-screen flex bg-slate-950 text-slate-100">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:px-3 focus:py-2 focus:rounded-lg focus:bg-indigo-600 focus:text-white focus:text-sm focus:font-semibold"
      >
        Skip to main content
      </a>
      <aside aria-label="Primary navigation" className="w-64 border-r border-slate-800 bg-slate-900/70 p-4 flex flex-col">
        <Link to="/" className="flex items-center gap-2.5 px-2 py-3 mb-6">
          <div className="h-9 w-9 rounded-lg bg-gradient-to-br from-rose-500 to-indigo-600 flex items-center justify-center font-black text-white shadow-lg">
            QA
          </div>
          <div>
            <div className="font-extrabold text-lg leading-none tracking-tight">QuestArena</div>
            <div className="text-[11px] text-rose-400 font-semibold uppercase tracking-wider">Live Skill Battle</div>
          </div>
        </Link>

        <nav className="space-y-1 flex-1">
          {navItems.map(({ to, label, icon: Icon, live }) => {
            const active = location.pathname === to || (to !== "/" && location.pathname.startsWith(to));
            return (
              <Link
                key={to}
                to={to}
                aria-current={active ? "page" : undefined}
                className={`flex items-center justify-between px-3 py-2.5 rounded-lg text-sm font-medium transition ${
                  active
                    ? "bg-indigo-600/20 text-indigo-300 border border-indigo-500/30"
                    : "text-slate-300 hover:bg-slate-800/70 hover:text-white"
                }`}
              >
                <span className="flex items-center gap-3">
                  <Icon className={`w-4 h-4 ${live ? "text-rose-400 animate-pulse" : ""}`} />
                  {label}
                </span>
                {live && (
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-rose-500/20 text-rose-300 font-bold">
                    LIVE
                  </span>
                )}
                {to === "/notifications" && unreadCount > 0 && (
                  <span
                    aria-label={`${unreadCount} unread notifications`}
                    className="text-[10px] px-1.5 py-0.5 rounded-full bg-indigo-500 text-white font-bold"
                  >
                    {unreadCount}
                  </span>
                )}
              </Link>
            );
          })}
        </nav>

        {user ? (
          <div className="pt-4 border-t border-slate-800 space-y-3">
            <div className="px-2 space-y-1.5">
              <div className="flex items-center justify-between text-sm font-semibold">
                <span className="truncate">{user.username}</span>
                <span className="text-xs text-amber-400">LVL {user.level}</span>
              </div>
              <div className="h-1.5 w-full rounded-full bg-slate-800 overflow-hidden">
                <div className="h-full bg-gradient-to-r from-indigo-500 to-rose-500" style={{ width: `${xpProgress}%` }} />
              </div>
              <div className="text-[11px] text-slate-400">{user.xp} XP • {user.streak_days}d streak</div>
            </div>
            <button
              onClick={logout}
              className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-slate-300 hover:bg-slate-800 hover:text-white"
            >
              <LogOut className="w-4 h-4" />
              Sign Out
            </button>
          </div>
        ) : (
          <div className="pt-4 border-t border-slate-800 flex flex-col gap-2">
            <Link
              to="/login"
              className="w-full text-center py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium"
            >
              Sign In
            </Link>
            <Link
              to="/register"
              className="w-full text-center py-2 rounded-lg border border-slate-700 hover:bg-slate-800 text-sm font-medium"
            >
              Create Account
            </Link>
          </div>
        )}
      </aside>

      <main id="main-content" tabIndex={-1} className="flex-1 p-8 overflow-y-auto focus:outline-none">
        <ErrorBoundary>
          <Outlet />
        </ErrorBoundary>
      </main>
    </div>
  );
}
