import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Swords, Trophy, Flame, Radio, Zap, Gift } from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";
import type { Challenge } from "./ChallengesPage";

interface ArenaRoomSummary {
  code: string;
  title: string;
  status: string;
  player_count: number;
}

interface RewardsSummary {
  checked_in_today: boolean;
  checkin_date: string;
  streak_days: number;
  total_checkins: number;
  redeemed_referrals: number;
  active_referral_code: string | null;
  next_checkin_xp: number;
}

interface QuestProgressItem {
  id: number;
  title: string;
  cadence: string;
  target_count: number;
  xp_reward: number;
  progress_count: number;
  completed: boolean;
  claimed: boolean;
}

export function DashboardPage() {
  const { user, refreshUser } = useAuth();
  const [rooms, setRooms] = useState<ArenaRoomSummary[]>([]);
  const [quests, setQuests] = useState<Challenge[]>([]);
  const [activeQuests, setActiveQuests] = useState<QuestProgressItem[]>([]);
  const [checkinMsg, setCheckinMsg] = useState("");
  const [rewards, setRewards] = useState<RewardsSummary | null>(null);
  const [referralInput, setReferralInput] = useState("");

  useEffect(() => {
    void apiRequest<ArenaRoomSummary[]>("/arena/rooms").then(setRooms).catch(() => {});
    void apiRequest<Challenge[]>("/challenges").then((d) => setQuests(d.slice(0, 3))).catch(() => {});
  }, []);

  useEffect(() => {
    if (!user) return;
    void apiRequest<RewardsSummary>("/rewards/summary").then(setRewards).catch(() => {});
    void apiRequest<QuestProgressItem[]>("/gamification/v2/quests/my").then(setActiveQuests).catch(() => {});
  }, [user]);

  const handleClaimQuest = async (questId: number) => {
    const res = await apiRequest<{ xp_awarded: number }>(`/gamification/v2/quests/${questId}/claim`, {
      method: "POST",
    });
    setCheckinMsg(`Quest completed! Claimed +${res.xp_awarded} XP.`);
    setActiveQuests((prev) => prev.map((q) => (q.id === questId ? { ...q, claimed: true } : q)));
    await refreshUser();
  };

  const handleDailyCheckin = async () => {
    const res = await apiRequest<{ already_checked_in: boolean; xp_awarded: number }>("/rewards/daily-checkin", {
      method: "POST",
    });
    setCheckinMsg(
      res.already_checked_in
        ? "Already claimed today's check-in bonus!"
        : `Claimed +${res.xp_awarded} daily check-in XP!`
    );
    await refreshUser();
    void apiRequest<RewardsSummary>("/rewards/summary").then(setRewards).catch(() => {});
  };

  const handleGenerateReferral = async () => {
    const res = await apiRequest<{ referral_code: string }>("/rewards/referral-code");
    setRewards((prev) => (prev ? { ...prev, active_referral_code: res.referral_code } : prev));
    setCheckinMsg(`Your referral code: ${res.referral_code}`);
  };

  const handleRedeemReferral = async () => {
    if (!referralInput.trim()) return;
    try {
      const res = await apiRequest<{ bonus_xp: number }>("/rewards/redeem-referral", {
        method: "POST",
        body: JSON.stringify({ referral_code: referralInput.trim() }),
      });
      setCheckinMsg(`Referral redeemed! +${res.bonus_xp} XP awarded.`);
      setReferralInput("");
      await refreshUser();
    } catch (err) {
      setCheckinMsg(err instanceof Error ? err.message : "Could not redeem referral code.");
    }
  };

  return (
    <div className="space-y-8">
      <div className="bg-gradient-to-r from-rose-950/60 via-slate-900 to-indigo-950/60 border border-rose-500/30 rounded-2xl p-8">
        <div className="inline-flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-rose-300 mb-3">
          <Radio className="w-3.5 h-3.5 animate-pulse" /> Season 1 Live
        </div>
        <h1 className="text-3xl font-extrabold mb-2">
          {user ? `Ready for Battle, ${user.full_name || user.username}?` : "Enter the QuestArena"}
        </h1>
        <p className="text-slate-300 max-w-2xl">
          Jump into real-time multiplayer WebSocket blitzes, conquer coding boss battles, race timed aptitude sprints,
          and climb the global Hall of Fame.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link to="/arena" className="px-5 py-2.5 rounded-xl bg-rose-600 hover:bg-rose-500 font-bold text-sm">
            Enter Live Arena
          </Link>
          <Link to="/challenges" className="px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 font-bold text-sm">
            Play Quests
          </Link>
          {user && (
            <button
              onClick={() => void handleDailyCheckin()}
              className="flex items-center gap-1.5 px-5 py-2.5 rounded-xl bg-amber-600 hover:bg-amber-500 font-bold text-sm"
            >
              <Gift className="w-4 h-4" /> Daily Check-In
            </button>
          )}
        </div>
        {checkinMsg && <div className="mt-3 text-sm text-amber-300 font-medium">{checkinMsg}</div>}
        {user && rewards && (
          <div className="mt-5 pt-4 border-t border-slate-800/80 flex flex-wrap items-center justify-between gap-4 text-xs text-slate-300">
            <div className="flex flex-wrap items-center gap-4">
              <span>Check-ins: <strong>{rewards.total_checkins}</strong></span>
              <span>Next Bonus: <strong>+{rewards.next_checkin_xp} XP</strong></span>
              <span>Referrals Redeemed: <strong>{rewards.redeemed_referrals}</strong></span>
              {rewards.active_referral_code ? (
                <span>Code: <code className="px-1.5 py-0.5 rounded bg-slate-800 text-amber-300">{rewards.active_referral_code}</code></span>
              ) : (
                <button
                  onClick={() => void handleGenerateReferral()}
                  className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-amber-300 font-semibold"
                >
                  Get Referral Code
                </button>
              )}
            </div>
            <div className="flex items-center gap-2">
              <input
                value={referralInput}
                onChange={(e) => setReferralInput(e.target.value)}
                placeholder="Enter referral code"
                className="px-2.5 py-1 rounded bg-slate-950 border border-slate-700 text-slate-200"
              />
              <button
                onClick={() => void handleRedeemReferral()}
                className="px-2.5 py-1 rounded bg-indigo-600 hover:bg-indigo-500 text-white font-semibold"
              >
                Redeem
              </button>
            </div>
          </div>
        )}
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
            <span>Player Level</span>
            <Zap className="w-4 h-4 text-indigo-400" />
          </div>
          <div className="text-2xl font-bold">Level {user ? user.level : 1}</div>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
          <div className="flex items-center justify-between text-slate-400 text-sm mb-2">
            <span>Win Streak</span>
            <Flame className="w-4 h-4 text-orange-400" />
          </div>
          <div className="text-2xl font-bold">{user ? user.streak_days : 0} days</div>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
          <div className="flex items-center justify-between text-slate-400 text-sm mb-2">
            <span>Live Rooms</span>
            <Swords className="w-4 h-4 text-rose-400" />
          </div>
          <div className="text-2xl font-bold">{rooms.length} Active</div>
        </div>
      </div>

      {activeQuests.length > 0 && (
        <div className="space-y-4">
          <h2 className="text-xl font-bold">Daily, Weekly &amp; Seasonal Quests</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {activeQuests.map((aq) => (
              <div key={aq.id} className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-2">
                <div className="flex justify-between text-xs uppercase text-slate-400">
                  <span>{aq.cadence}</span>
                  <span className="text-amber-400 font-bold">+{aq.xp_reward} XP</span>
                </div>
                <div className="font-semibold text-sm">{aq.title}</div>
                <div className="text-xs text-slate-400">
                  Progress: {aq.progress_count}/{aq.target_count}
                </div>
                {aq.completed && !aq.claimed && (
                  <button
                    type="button"
                    onClick={() => void handleClaimQuest(aq.id)}
                    className="w-full py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white"
                  >
                    Claim +{aq.xp_reward} XP
                  </button>
                )}
                {aq.claimed && <div className="text-xs text-emerald-400 font-medium">Claimed</div>}
              </div>
            ))}
          </div>
        </div>
      )}

      {quests.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-bold">Featured Quests</h2>
            <Link to="/challenges" className="text-sm text-indigo-400 hover:underline">
              View All
            </Link>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {quests.map((q) => (
              <Link
                key={q.id}
                to={`/challenges/${q.id}`}
                className="bg-slate-900 border border-slate-800 hover:border-indigo-500/50 rounded-xl p-5 transition"
              >
                <div className="flex justify-between text-xs text-slate-400 uppercase mb-2">
                  <span>{q.category}</span>
                  <span className="text-amber-400 font-bold">{q.xp_reward} XP</span>
                </div>
                <div className="font-bold text-lg">{q.title}</div>
                <p className="text-xs text-slate-400 mt-1 line-clamp-2">{q.description}</p>
              </Link>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
