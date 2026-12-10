import { useEffect, useState } from "react";
import { Trophy, Award, Flame, Gift, Swords } from "lucide-react";
import { apiRequest } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { Button } from "../components/ui/Button";
import { Tabs } from "../components/ui/Tabs";
import { useAuth } from "../context/AuthContext";

interface LeaderboardEntry {
  rank: number;
  user_id: number;
  username: string;
  xp: number;
  level: number;
  streak_days: number;
  badges_count: number;
}

interface EloEntry {
  rank: number;
  user_id: number;
  username: string;
  elo: number;
  wins: number;
  losses: number;
}

interface BadgeItem {
  id: number;
  code: string;
  name: string;
  description: string;
  xp_threshold: number;
  unlocked: boolean;
}

interface RewardCatalogEntry {
  id: number;
  code: string;
  title: string;
  description: string;
  xp_cost: number;
  category: string;
  stock_remaining: number | null;
}

export function LeaderboardPage() {
  const { user, refreshUser } = useAuth();
  const [tab, setTab] = useState<"global" | "elo" | "coding" | "quiz">("global");
  const [entries, setEntries] = useState<LeaderboardEntry[]>([]);
  const [eloEntries, setEloEntries] = useState<EloEntry[]>([]);
  const [catEntries, setCatEntries] = useState<Array<{ rank: number; username: string; passed_count: number; average_score: number }>>([]);
  const [badges, setBadges] = useState<BadgeItem[]>([]);
  const [catalog, setCatalog] = useState<RewardCatalogEntry[]>([]);
  const [myRank, setMyRank] = useState<{ rank: number; total_users: number; percentile: number; xp_to_next_rank: number } | null>(null);
  const [rewardMsg, setRewardMsg] = useState("");

  useEffect(() => {
    void apiRequest<BadgeItem[]>("/gamification/badges").then(setBadges).catch(() => {});
    void apiRequest<RewardCatalogEntry[]>("/gamification/rewards/catalog").then(setCatalog).catch(() => {});
    if (user) {
      void apiRequest<{ rank: number; total_users: number; percentile: number; xp_to_next_rank: number }>(
        "/gamification/leaderboard/me"
      )
        .then(setMyRank)
        .catch(() => {});
    } else {
      setMyRank(null);
    }
  }, [user]);

  const handleRedeem = async (item: RewardCatalogEntry) => {
    try {
      const res = await apiRequest<{ title: string; remaining_xp: number }>(`/gamification/rewards/${item.id}/redeem`, {
        method: "POST",
        body: JSON.stringify({}),
      });
      setRewardMsg(`Redeemed "${res.title}"! Remaining XP: ${res.remaining_xp}`);
      await refreshUser();
    } catch (err) {
      setRewardMsg(err instanceof Error ? err.message : "Could not redeem reward.");
    }
  };

  useEffect(() => {
    if (tab === "global") {
      void apiRequest<LeaderboardEntry[]>("/gamification/leaderboard").then(setEntries).catch(() => {});
    } else if (tab === "elo") {
      void apiRequest<EloEntry[]>("/matchmaking/elo-leaderboard").then(setEloEntries).catch(() => {});
    } else {
      void apiRequest<Array<{ rank: number; username: string; passed_count: number; average_score: number }>>(
        `/gamification/leaderboard/category/${tab}`
      )
        .then(setCatEntries)
        .catch(() => {});
    }
  }, [tab]);

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Trophy className="w-6 h-6 text-amber-400" /> Global Leaderboard
          </h1>
          <p className="text-slate-400 text-sm">Live rankings powered by verified XP, Elo duels, and category wins.</p>
        </div>
        <Tabs
          tabs={[
            { id: "global", label: "Global XP" },
            { id: "elo", label: "1v1 Elo", icon: <Swords className="w-3.5 h-3.5" /> },
            { id: "coding", label: "Coding" },
            { id: "quiz", label: "Quiz" },
          ]}
          active={tab}
          onChange={setTab}
        />
      </div>

      {myRank && (
        <div className="rounded-xl bg-indigo-950/40 border border-indigo-500/30 px-4 py-3 flex flex-wrap items-center justify-between gap-4 text-sm">
          <div>
            <span className="text-slate-400">Your Global Rank:</span>{" "}
            <span className="font-bold text-amber-400">#{myRank.rank}</span>{" "}
            <span className="text-slate-400">of {myRank.total_users} (Top {myRank.percentile}%)</span>
          </div>
          <div className="text-xs text-indigo-300">
            {myRank.xp_to_next_rank > 0 ? `${myRank.xp_to_next_rank} XP to next rank` : "Leading the arena!"}
          </div>
        </div>
      )}

      {tab === "global" && (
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
      )}

      {tab === "elo" && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-950/60 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="px-5 py-3">Rank</th>
                <th className="px-5 py-3">Duelist</th>
                <th className="px-5 py-3">W / L</th>
                <th className="px-5 py-3 text-right">Elo</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {eloEntries.map((e) => (
                <tr key={e.user_id}>
                  <td className="px-5 py-3 font-bold text-rose-400">#{e.rank}</td>
                  <td className="px-5 py-3 font-medium">{e.username}</td>
                  <td className="px-5 py-3">{e.wins}W / {e.losses}L</td>
                  <td className="px-5 py-3 text-right font-bold text-indigo-300">{e.elo}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {(tab === "coding" || tab === "quiz") && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-950/60 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="px-5 py-3">Rank</th>
                <th className="px-5 py-3">Competitor</th>
                <th className="px-5 py-3">Passed</th>
                <th className="px-5 py-3 text-right">Avg Score</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {catEntries.map((e) => (
                <tr key={e.username}>
                  <td className="px-5 py-3 font-bold text-amber-400">#{e.rank}</td>
                  <td className="px-5 py-3 font-medium">{e.username}</td>
                  <td className="px-5 py-3">{e.passed_count}</td>
                  <td className="px-5 py-3 text-right font-semibold text-emerald-400">{e.average_score}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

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

      <div>
        <h2 className="text-xl font-bold mb-3 flex items-center gap-2">
          <Gift className="w-5 h-5 text-amber-400" /> XP Reward Store
        </h2>
        {rewardMsg && <div className="mb-3"><Alert tone="info">{rewardMsg}</Alert></div>}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {catalog.map((item) => (
            <div key={item.id} className="p-4 rounded-xl bg-slate-900 border border-slate-800 flex items-center justify-between gap-4">
              <div>
                <div className="font-semibold">{item.title}</div>
                <div className="text-xs text-slate-400 mt-0.5">{item.description}</div>
                <div className="text-xs text-amber-400 mt-1">{item.xp_cost} XP</div>
              </div>
              {user && (
                <Button size="sm" variant="secondary" onClick={() => void handleRedeem(item)}>
                  Redeem
                </Button>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
