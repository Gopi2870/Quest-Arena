import { useEffect, useState } from "react";
import { Trophy, Award, Flame } from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";

interface LeaderboardEntry {
  rank: number;
  user_id: number;
  username: string;
  full_name: string;
  xp: number;
  level: number;
  streak_days: number;
  badges_count: number;
}

interface BadgeItem {
  id: number;
  code: string;
  name: string;
  description: string;
  xp_threshold: number;
  unlocked: boolean;
}

interface XPItem {
  id: number;
  amount: number;
  reason: string;
  created_at: string;
}

export function LeaderboardPage() {
  const { user } = useAuth();
  const [entries, setEntries] = useState<LeaderboardEntry[]>([]);
  const [badges, setBadges] = useState<BadgeItem[]>([]);
  const [history, setHistory] = useState<XPItem[]>([]);

  useEffect(() => {
    void apiRequest<LeaderboardEntry[]>("/gamification/leaderboard").then(setEntries).catch(() => {});
    void apiRequest<BadgeItem[]>("/gamification/badges").then(setBadges).catch(() => {});
    if (user) {
      void apiRequest<XPItem[]>("/gamification/me/xp-history").then(setHistory).catch(() => {});
    }
  }, [user]);

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Trophy className="w-6 h-6 text-amber-400" /> Global Leaderboard
        </h1>
        <p className="text-slate-400 text-sm">Live rankings powered by verified XP transactions.</p>
      </div>

      <div className="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-950/60 text-slate-400 border-b border-slate-800">
            <tr>
              <th className="px-5 py-3">Rank</th>
              <th className="px-5 py-3">Competitor</th>
              <th className="px-5 py-3">Level</th>
              <th className="px-5 py-3">Streak</th>
              <th className="px-5 py-3">Badges</th>
              <th className="px-5 py-3 text-right">XP</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {entries.map((e) => (
              <tr key={e.user_id} className="hover:bg-slate-800/30">
                <td className="px-5 py-3 font-bold text-amber-400">#{e.rank}</td>
                <td className="px-5 py-3 font-medium">{e.username}</td>
                <td className="px-5 py-3">Lvl {e.level}</td>
                <td className="px-5 py-3">
                  <span className="inline-flex items-center gap-1 text-orange-400">
                    <Flame className="w-3.5 h-3.5" /> {e.streak_days}d
                  </span>
                </td>
                <td className="px-5 py-3">{e.badges_count}</td>
                <td className="px-5 py-3 text-right font-semibold text-indigo-300">{e.xp} XP</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div>
        <h2 className="text-xl font-bold mb-3 flex items-center gap-2">
          <Award className="w-5 h-5 text-indigo-400" /> Achievements
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {badges.map((b) => (
            <div
              key={b.id}
              className={`p-4 rounded-xl border ${
                b.unlocked ? "bg-indigo-950/30 border-indigo-500/40" : "bg-slate-900 border-slate-800 opacity-60"
              }`}
            >
              <div className="font-semibold">{b.name}</div>
              <div className="text-xs text-slate-400 mt-1">{b.description}</div>
              <div className="text-xs text-amber-400 mt-2">
                {b.unlocked ? "Unlocked ✓" : `Requires ${b.xp_threshold} XP`}
              </div>
            </div>
          ))}
        </div>
      </div>

      {user && history.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
          <h2 className="font-semibold text-lg mb-3">Recent XP Transactions</h2>
          <div className="space-y-2 text-sm">
            {history.map((item) => (
              <div key={item.id} className="flex justify-between p-2.5 rounded-lg bg-slate-950 border border-slate-800">
                <span>{item.reason}</span>
                <span className="text-emerald-400 font-semibold">+{item.amount} XP</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
