import { useEffect, useState } from "react";
import { Crown, Flame } from "lucide-react";
import { apiRequest } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { DataTable } from "../components/ui/DataTable";
import { useAuth } from "../context/AuthContext";

interface Season {
  id: number;
  name: string;
  slug: string;
  xp_multiplier: number;
  is_active: boolean;
}

interface SeasonStanding {
  rank: number;
  user_id: number;
  username: string;
  season_xp: number;
  wins: number;
  rank_tier: string;
}

export function SeasonsPage() {
  const { user, refreshUser } = useAuth();
  const [seasons, setSeasons] = useState<Season[]>([]);
  const [selected, setSelected] = useState<Season | null>(null);
  const [standings, setStandings] = useState<SeasonStanding[]>([]);
  const [notice, setNotice] = useState("");

  useEffect(() => {
    void apiRequest<Season[]>("/seasons")
      .then((list) => {
        setSeasons(list);
        if (list.length > 0) setSelected(list[0]);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (selected) {
      void apiRequest<SeasonStanding[]>(`/seasons/${selected.id}/leaderboard`)
        .then(setStandings)
        .catch(() => setStandings([]));
    }
  }, [selected]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Crown className="w-6 h-6 text-amber-400" /> Competitive Seasons
        </h1>
        <p className="text-slate-400 text-sm">Climb from Bronze to Grandmaster with seasonal XP multipliers.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {seasons.map((s) => (
          <Card key={s.id} className={selected?.id === s.id ? "border-amber-500/50" : ""}>
            <div onClick={() => setSelected(s)} className="cursor-pointer space-y-2">
              <div className="flex items-center justify-between">
                <Badge tone={s.is_active ? "emerald" : "slate"}>{s.is_active ? "Active" : "Ended"}</Badge>
                <span className="text-xs font-bold text-amber-400 flex items-center gap-1">
                  <Flame className="w-3.5 h-3.5" /> {s.xp_multiplier}x XP
                </span>
              </div>
              <div className="font-bold text-lg">{s.name}</div>
            </div>
          </Card>
        ))}
      </div>

      {notice && <Alert tone="success">{notice}</Alert>}

      {selected && (
        <div className="space-y-3">
          <div className="flex items-center justify-between gap-3">
            <h2 className="font-semibold text-lg">{selected.name} — Standings</h2>
            {user && !selected.is_active && (
              <Button
                size="sm"
                onClick={() => {
                  void apiRequest<{ reward_xp: number; awarded: boolean; rank_tier: string }>(
                    `/seasons/${selected.id}/claim-reward`,
                    { method: "POST" }
                  )
                    .then((res) => {
                      setNotice(
                        res.awarded
                          ? `Claimed +${res.reward_xp} XP for ${res.rank_tier} tier!`
                          : `Already claimed ${res.rank_tier} season reward.`
                      );
                      void refreshUser();
                    })
                    .catch((err: Error) => setNotice(err.message));
                }}
              >
                Claim Season Reward
              </Button>
            )}
          </div>
          <DataTable
            columns={[
              { key: "rank", header: "Rank", render: (r: SeasonStanding) => <span className="font-bold text-amber-400">#{r.rank}</span> },
              { key: "user", header: "Competitor", render: (r: SeasonStanding) => r.username },
              { key: "tier", header: "Tier", render: (r: SeasonStanding) => <Badge tone="indigo">{r.rank_tier}</Badge> },
              { key: "wins", header: "Wins", render: (r: SeasonStanding) => r.wins },
              { key: "xp", header: "Season XP", align: "right", render: (r: SeasonStanding) => <span className="font-bold">{r.season_xp}</span> },
            ]}
            rows={standings}
            keyExtractor={(r) => r.user_id}
            emptyMessage="No seasonal standings recorded yet."
          />
        </div>
      )}
    </div>
  );
}
