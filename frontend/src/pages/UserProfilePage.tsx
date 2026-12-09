import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Award, Flame, Trophy } from "lucide-react";
import { apiRequest } from "../api/client";
import { Badge } from "../components/ui/Badge";
import { Card } from "../components/ui/Card";

interface PublicProfile {
  id: number;
  username: string;
  full_name: string;
  bio: string;
  role: string;
  xp: number;
  level: number;
  streak_days: number;
  badges_count: number;
}

export function UserProfilePage() {
  const { username } = useParams();
  const [profile, setProfile] = useState<PublicProfile | null>(null);

  useEffect(() => {
    if (username) {
      void apiRequest<PublicProfile>(`/users/${username}`).then(setProfile).catch(() => {});
    }
  }, [username]);

  if (!profile) {
    return <div className="text-slate-400">Loading competitor profile...</div>;
  }

  return (
    <div className="max-w-3xl space-y-6">
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-bold">{profile.full_name || profile.username}</h1>
              <Badge tone="indigo">@{profile.username}</Badge>
            </div>
            <p className="text-slate-400 text-sm mt-1">{profile.bio || "QuestArena Competitor"}</p>
          </div>
          <div className="text-right">
            <div className="text-2xl font-extrabold text-amber-400">Level {profile.level}</div>
            <div className="text-xs text-slate-400">{profile.xp} XP</div>
          </div>
        </div>
      </Card>

      <div className="grid grid-cols-3 gap-4">
        <Card>
          <div className="flex items-center gap-2 text-slate-400 text-xs mb-1">
            <Trophy className="w-4 h-4 text-amber-400" /> Total XP
          </div>
          <div className="text-xl font-bold">{profile.xp}</div>
        </Card>
        <Card>
          <div className="flex items-center gap-2 text-slate-400 text-xs mb-1">
            <Flame className="w-4 h-4 text-orange-400" /> Streak
          </div>
          <div className="text-xl font-bold">{profile.streak_days} days</div>
        </Card>
        <Card>
          <div className="flex items-center gap-2 text-slate-400 text-xs mb-1">
            <Award className="w-4 h-4 text-indigo-400" /> Badges
          </div>
          <div className="text-xl font-bold">{profile.badges_count}</div>
        </Card>
      </div>
    </div>
  );
}
