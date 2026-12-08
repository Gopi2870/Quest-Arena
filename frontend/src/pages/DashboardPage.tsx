import { Link } from "react-router-dom";
import { Swords, Trophy, Sparkles, Flame } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export function DashboardPage() {
  const { user } = useAuth();

  return (
    <div className="space-y-8">
      <div className="bg-gradient-to-r from-indigo-900/50 via-slate-900 to-purple-900/40 border border-indigo-500/30 rounded-2xl p-8">
        <h1 className="text-3xl font-bold mb-2">
          {user ? `Welcome back, ${user.full_name || user.username}` : "Welcome to QuestArena"}
        </h1>
        <p className="text-slate-300 max-w-2xl">
          Master coding sandboxes, timed quizzes, aptitude assessments, and design critiques. Climb the global
          leaderboard, join team tournaments, and unlock AI-powered coaching.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link to="/challenges" className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 font-medium text-sm">
            Explore Challenges
          </Link>
          <Link to="/tournaments" className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 font-medium text-sm">
            View Tournaments
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
          <div className="flex items-center justify-between text-slate-400 text-sm mb-2">
            <span>Total XP</span>
            <Trophy className="w-4 h-4 text-amber-400" />
          </div>
          <div className="text-2xl font-bold">{user ? user.xp : 0}</div>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
          <div className="flex items-center justify-between text-slate-400 text-sm mb-2">
            <span>Current Level</span>
            <Sparkles className="w-4 h-4 text-indigo-400" />
          </div>
          <div className="text-2xl font-bold">Level {user ? user.level : 1}</div>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
          <div className="flex items-center justify-between text-slate-400 text-sm mb-2">
            <span>Active Streak</span>
            <Flame className="w-4 h-4 text-orange-400" />
          </div>
          <div className="text-2xl font-bold">{user ? user.streak_days : 0} days</div>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
          <div className="flex items-center justify-between text-slate-400 text-sm mb-2">
            <span>Categories</span>
            <Swords className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-bold">4 Arenas</div>
        </div>
      </div>
    </div>
  );
}
