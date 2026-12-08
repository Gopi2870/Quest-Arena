import { Link, Outlet, useLocation } from "react-router-dom";
import { Trophy, Swords, Award, Users, Building2, CreditCard, Sparkles, LogOut, LayoutDashboard } from "lucide-react";
import { useAuth } from "../context/AuthContext";

const navItems = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/challenges", label: "Challenges", icon: Swords },
  { to: "/leaderboard", label: "Leaderboard", icon: Trophy },
  { to: "/tournaments", label: "Tournaments", icon: Award },
  { to: "/teams", label: "Teams", icon: Users },
  { to: "/ai", label: "AI Studio", icon: Sparkles },
  { to: "/organizations", label: "Organizations", icon: Building2 },
  { to: "/billing", label: "Plans", icon: CreditCard },
];

export function Layout() {
  const { user, logout } = useAuth();
  const location = useLocation();

  return (
    <div className="min-h-screen flex bg-slate-950 text-slate-100">
      <aside className="w-64 border-r border-slate-800 bg-slate-900/60 p-4 flex flex-col">
        <Link to="/" className="flex items-center gap-2 px-2 py-3 mb-6">
          <div className="h-9 w-9 rounded-lg bg-indigo-600 flex items-center justify-center font-bold text-white">
            QA
          </div>
          <div>
            <div className="font-bold text-lg leading-none">QuestArena</div>
            <div className="text-xs text-slate-400">Skill & AI Platform</div>
          </div>
        </Link>

        <nav className="space-y-1 flex-1">
          {navItems.map(({ to, label, icon: Icon }) => {
            const active = location.pathname === to || (to !== "/" && location.pathname.startsWith(to));
            return (
              <Link
                key={to}
                to={to}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition ${
                  active
                    ? "bg-indigo-600/20 text-indigo-300 border border-indigo-500/30"
                    : "text-slate-300 hover:bg-slate-800/70 hover:text-white"
                }`}
              >
                <Icon className="w-4 h-4" />
                {label}
              </Link>
            );
          })}
        </nav>

        {user ? (
          <div className="pt-4 border-t border-slate-800 space-y-3">
            <div className="px-2">
              <div className="text-sm font-semibold truncate">{user.username}</div>
              <div className="text-xs text-indigo-400">
                Lvl {user.level} • {user.xp} XP
              </div>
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

      <main className="flex-1 p-8 overflow-y-auto">
        <Outlet />
      </main>
    </div>
  );
}
