import React, { useEffect, useState } from "react";
import { Award, Plus, Play } from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";

interface Tournament {
  id: number;
  title: string;
  description: string;
  format: "single_elimination" | "round_robin";
  status: "registration" | "active" | "completed";
  max_teams: number;
  xp_prize: number;
  creator_id: number;
  winner_team_id: number | null;
}

interface Match {
  id: number;
  round_number: number;
  match_order: number;
  team_a_id: number | null;
  team_b_id: number | null;
  winner_team_id: number | null;
  status: string;
}

interface TournamentDetail extends Tournament {
  entries: number[];
  matches: Match[];
}

interface LeagueRow {
  rank: number;
  team_id: number;
  team_name: string;
  played: number;
  wins: number;
  losses: number;
  points: number;
  score_diff: number;
}

interface TournamentAnalytics {
  registered_teams: number;
  total_matches: number;
  completed_matches: number;
  completion_rate_percent: number;
}

export function TournamentsPage() {
  const { user } = useAuth();
  const [tournaments, setTournaments] = useState<Tournament[]>([]);
  const [selected, setSelected] = useState<TournamentDetail | null>(null);
  const [leagueTable, setLeagueTable] = useState<LeagueRow[]>([]);
  const [tAnalytics, setTAnalytics] = useState<TournamentAnalytics | null>(null);
  const [title, setTitle] = useState("");
  const [xpPrize, setXpPrize] = useState(500);
  const [teamIdInput, setTeamIdInput] = useState("");
  const [message, setMessage] = useState("");
  const [matchHistory, setMatchHistory] = useState<
    Array<{ match_id: number; tournament_id: number; round_number: number; winner_team_id: number | null }>
  >([]);
  const [divisions, setDivisions] = useState<Array<{ id: number; name: string; min_elo: number; max_elo: number }>>([]);
  const [disputeMatchId, setDisputeMatchId] = useState("");
  const [disputeReason, setDisputeReason] = useState("");

  const load = async () => {
    const [data, history] = await Promise.all([
      apiRequest<Tournament[]>("/tournaments"),
      apiRequest<Array<{ match_id: number; tournament_id: number; round_number: number; winner_team_id: number | null }>>(
        "/tournaments/v2/matches/history"
      ).catch(() => []),
    ]);
    setTournaments(data);
    setMatchHistory(history);
  };

  useEffect(() => {
    void load().catch(() => {});
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest<Tournament>("/tournaments", {
      method: "POST",
      body: JSON.stringify({ title, xp_prize: Number(xpPrize) }),
    });
    setTitle("");
    setMessage("Tournament created!");
    await load();
  };

  const selectTournament = async (id: number) => {
    const [detail, league, stats, divs] = await Promise.all([
      apiRequest<TournamentDetail>(`/tournaments/${id}`),
      apiRequest<{ standings: LeagueRow[] }>(`/tournaments/${id}/league-table`).catch(() => ({ standings: [] })),
      apiRequest<TournamentAnalytics>(`/tournaments/${id}/analytics`).catch(() => null),
      apiRequest<Array<{ id: number; name: string; min_elo: number; max_elo: number }>>(
        `/tournaments/v2/${id}/divisions`
      ).catch(() => []),
    ]);
    setSelected(detail);
    setLeagueTable(league.standings);
    setTAnalytics(stats);
    setDivisions(divs);
  };

  const handleRaiseDispute = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!disputeMatchId || !disputeReason.trim()) return;
    await apiRequest(`/tournaments/v2/matches/${disputeMatchId}/disputes`, {
      method: "POST",
      body: JSON.stringify({ reason: disputeReason.trim() }),
    });
    setDisputeReason("");
    setMessage(`Dispute submitted for Match #${disputeMatchId}.`);
  };

  const handleRegisterTeam = async () => {
    if (!selected || !teamIdInput) return;
    await apiRequest(`/tournaments/${selected.id}/register`, {
      method: "POST",
      body: JSON.stringify({ team_id: Number(teamIdInput) }),
    });
    setMessage("Team registered!");
    await selectTournament(selected.id);
  };

  const handleStart = async () => {
    if (!selected) return;
    await apiRequest(`/tournaments/${selected.id}/start`, { method: "POST" });
    setMessage("Bracket generated!");
    await selectTournament(selected.id);
    await load();
  };

  const handleReportWinner = async (matchId: number, winnerTeamId: number) => {
    if (!selected) return;
    await apiRequest(`/tournaments/${selected.id}/matches/${matchId}/result`, {
      method: "POST",
      body: JSON.stringify({ winner_team_id: winnerTeamId, score_a: 1, score_b: 0 }),
    });
    await selectTournament(selected.id);
    await load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Award className="w-6 h-6 text-amber-400" /> Tournaments
        </h1>
        <p className="text-slate-400 text-sm">Bracketed team competitions with automated XP prize payouts.</p>
      </div>

      {message && <div className="p-3 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-sm">{message}</div>}

      {user && (
        <form onSubmit={handleCreate} className="bg-slate-900 border border-slate-800 rounded-xl p-5 flex flex-wrap gap-3 items-center">
          <input
            type="text"
            required
            placeholder="New tournament title"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="flex-1 min-w-[200px] px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
          />
          <input
            type="number"
            min={50}
            value={xpPrize}
            onChange={(e) => setXpPrize(Number(e.target.value))}
            className="w-28 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
          />
          <button type="submit" className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium">
            <Plus className="w-4 h-4" /> Create Tournament
          </button>
        </form>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {tournaments.map((t) => (
          <div
            key={t.id}
            onClick={() => void selectTournament(t.id)}
            className="bg-slate-900 border border-slate-800 hover:border-indigo-500/50 rounded-xl p-5 cursor-pointer transition"
          >
            <div className="flex justify-between items-center mb-2">
              <span className="text-xs uppercase px-2 py-0.5 rounded bg-slate-800 text-slate-300">{t.status}</span>
              <span className="text-xs text-amber-400 font-semibold">{t.xp_prize} XP Prize</span>
            </div>
            <h3 className="font-semibold text-lg">{t.title}</h3>
            <p className="text-xs text-slate-400 mt-1 capitalize">{t.format.replace("_", " ")}</p>
          </div>
        ))}
      </div>

      {selected && (
        <div className="bg-slate-900 border border-indigo-500/40 rounded-2xl p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-xl font-bold">{selected.title}</h2>
              <div className="text-xs text-slate-400">
                Registered Teams: {selected.entries.length} • Status: {selected.status}
                {selected.winner_team_id && ` • Champion: Team #${selected.winner_team_id}`}
              </div>
            </div>
            {user && selected.status === "registration" && (
              <div className="flex items-center gap-2">
                <input
                  type="number"
                  placeholder="Team ID"
                  value={teamIdInput}
                  onChange={(e) => setTeamIdInput(e.target.value)}
                  className="w-24 px-2.5 py-1.5 rounded bg-slate-950 border border-slate-700 text-sm"
                />
                <button onClick={handleRegisterTeam} className="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-sm">
                  Register Team
                </button>
                <button
                  onClick={handleStart}
                  className="flex items-center gap-1 px-3 py-1.5 rounded bg-emerald-600 hover:bg-emerald-500 text-sm font-medium"
                >
                  <Play className="w-3.5 h-3.5" /> Start Bracket
                </button>
              </div>
            )}
          </div>

          {selected.matches.length > 0 && (
            <div className="space-y-2">
              <h3 className="font-semibold text-sm text-slate-300">Bracket Matches</h3>
              {selected.matches.map((m) => (
                <div key={m.id} className="flex flex-wrap items-center justify-between gap-2 p-3 rounded-lg bg-slate-950 border border-slate-800 text-sm">
                  <span>
                    Round {m.round_number} • Match #{m.match_order}: Team {m.team_a_id ?? "TBD"} vs Team{" "}
                    {m.team_b_id ?? "BYE"}
                  </span>
                  {m.winner_team_id ? (
                    <span className="text-emerald-400 font-semibold">Winner: Team #{m.winner_team_id}</span>
                  ) : (
                    user &&
                    m.team_a_id &&
                    m.team_b_id && (
                      <div className="flex gap-2">
                        <button
                          onClick={() => void handleReportWinner(m.id, m.team_a_id!)}
                          className="text-xs px-2 py-1 rounded bg-indigo-600/30 hover:bg-indigo-600/50"
                        >
                          Team {m.team_a_id} Wins
                        </button>
                        <button
                          onClick={() => void handleReportWinner(m.id, m.team_b_id!)}
                          className="text-xs px-2 py-1 rounded bg-indigo-600/30 hover:bg-indigo-600/50"
                        >
                          Team {m.team_b_id} Wins
                        </button>
                      </div>
                    )
                  )}
                </div>
              ))}
            </div>
          )}

          {tAnalytics && (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs pt-2">
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                <div className="text-slate-400">Teams</div>
                <div className="font-bold text-base">{tAnalytics.registered_teams}</div>
              </div>
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                <div className="text-slate-400">Matches</div>
                <div className="font-bold text-base">{tAnalytics.completed_matches}/{tAnalytics.total_matches}</div>
              </div>
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                <div className="text-slate-400">Completion</div>
                <div className="font-bold text-base text-emerald-400">{tAnalytics.completion_rate_percent}%</div>
              </div>
            </div>
          )}

          {leagueTable.length > 0 && (
            <div className="space-y-2 pt-2">
              <h3 className="font-semibold text-sm text-slate-300">League Standings</h3>
              <div className="overflow-x-auto rounded-lg border border-slate-800">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-950 text-slate-400">
                    <tr>
                      <th className="px-3 py-2">#</th>
                      <th className="px-3 py-2">Team</th>
                      <th className="px-3 py-2">W-L</th>
                      <th className="px-3 py-2">Diff</th>
                      <th className="px-3 py-2 text-right">Pts</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800">
                    {leagueTable.map((row) => (
                      <tr key={row.team_id}>
                        <td className="px-3 py-2">{row.rank}</td>
                        <td className="px-3 py-2 font-medium">{row.team_name}</td>
                        <td className="px-3 py-2">{row.wins}-{row.losses}</td>
                        <td className="px-3 py-2">{row.score_diff}</td>
                        <td className="px-3 py-2 text-right font-bold text-amber-400">{row.points}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {divisions.length > 0 && (
            <div className="space-y-2 pt-3 border-t border-slate-800">
              <h3 className="text-sm font-semibold text-slate-400 uppercase tracking-wider">Skill Divisions</h3>
              <div className="flex flex-wrap gap-2 text-xs">
                {divisions.map((d) => (
                  <span key={d.id} className="px-2.5 py-1 rounded-lg bg-slate-950 border border-slate-800">
                    <strong>{d.name}</strong> ({d.min_elo}–{d.max_elo} ELO)
                  </span>
                ))}
              </div>
            </div>
          )}

          <form onSubmit={handleRaiseDispute} className="flex flex-wrap gap-2 pt-3 border-t border-slate-800 text-xs">
            <input
              type="number"
              placeholder="Match ID"
              value={disputeMatchId}
              onChange={(e) => setDisputeMatchId(e.target.value)}
              className="w-28 px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700"
            />
            <input
              type="text"
              placeholder="Dispute reason..."
              value={disputeReason}
              onChange={(e) => setDisputeReason(e.target.value)}
              className="flex-1 min-w-[180px] px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700"
            />
            <button
              type="submit"
              className="px-3 py-1.5 rounded-lg bg-rose-700 hover:bg-rose-600 text-white font-semibold"
            >
              Raise Match Dispute
            </button>
          </form>
        </div>
      )}

      {matchHistory.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-400 mb-3">
            Recent Completed Matches
          </h2>
          <div className="grid md:grid-cols-2 gap-2 text-xs">
            {matchHistory.slice(0, 6).map((m) => (
              <div
                key={m.match_id}
                className="flex items-center justify-between p-2.5 rounded-lg bg-slate-950 border border-slate-800"
              >
                <span>
                  Tournament #{m.tournament_id} · Round {m.round_number} (Match #{m.match_id})
                </span>
                <span className="font-semibold text-emerald-400">
                  {m.winner_team_id ? `Winner Team #${m.winner_team_id}` : "Completed"}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
