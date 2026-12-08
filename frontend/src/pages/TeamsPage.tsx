import React, { useEffect, useState } from "react";
import { Users, Plus, KeyRound } from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";

interface Team {
  id: number;
  name: string;
  invite_code: string;
  captain_id: number;
}

export function TeamsPage() {
  const { user } = useAuth();
  const [teams, setTeams] = useState<Team[]>([]);
  const [myTeams, setMyTeams] = useState<Team[]>([]);
  const [teamName, setTeamName] = useState("");
  const [inviteCode, setInviteCode] = useState("");
  const [message, setMessage] = useState("");

  const load = async () => {
    const all = await apiRequest<Team[]>("/teams");
    setTeams(all);
    if (user) {
      const mine = await apiRequest<Team[]>("/teams/my");
      setMyTeams(mine);
    }
  };

  useEffect(() => {
    void load().catch(() => {});
  }, [user]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    const created = await apiRequest<Team>("/teams", {
      method: "POST",
      body: JSON.stringify({ name: teamName }),
    });
    setTeamName("");
    setMessage(`Team "${created.name}" created! Invite code: ${created.invite_code}`);
    await load();
  };

  const handleJoin = async (e: React.FormEvent) => {
    e.preventDefault();
    const joined = await apiRequest<Team>("/teams/join", {
      method: "POST",
      body: JSON.stringify({ invite_code: inviteCode }),
    });
    setInviteCode("");
    setMessage(`Joined team "${joined.name}"!`);
    await load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Users className="w-6 h-6 text-indigo-400" /> Teams
        </h1>
        <p className="text-slate-400 text-sm">Form squads and compete together in QuestArena tournaments.</p>
      </div>

      {message && <div className="p-3 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-sm">{message}</div>}

      {user && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <form onSubmit={handleCreate} className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
            <h2 className="font-semibold flex items-center gap-2">
              <Plus className="w-4 h-4" /> Create Team
            </h2>
            <div className="flex gap-2">
              <input
                type="text"
                required
                placeholder="Team name"
                value={teamName}
                onChange={(e) => setTeamName(e.target.value)}
                className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
              />
              <button type="submit" className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium">
                Create
              </button>
            </div>
          </form>

          <form onSubmit={handleJoin} className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
            <h2 className="font-semibold flex items-center gap-2">
              <KeyRound className="w-4 h-4" /> Join by Invite Code
            </h2>
            <div className="flex gap-2">
              <input
                type="text"
                required
                placeholder="Invite code (e.g. A1B2C3D4)"
                value={inviteCode}
                onChange={(e) => setInviteCode(e.target.value)}
                className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm uppercase"
              />
              <button type="submit" className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-sm font-medium">
                Join
              </button>
            </div>
          </form>
        </div>
      )}

      {myTeams.length > 0 && (
        <div>
          <h2 className="font-semibold text-lg mb-3">My Teams</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {myTeams.map((t) => (
              <div key={t.id} className="bg-slate-900 border border-indigo-500/30 rounded-xl p-4">
                <div className="font-semibold">{t.name}</div>
                <div className="text-xs text-slate-400 mt-1">
                  Invite Code: <span className="font-mono text-indigo-300">{t.invite_code}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div>
        <h2 className="font-semibold text-lg mb-3">All Teams ({teams.length})</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {teams.map((t) => (
            <div key={t.id} className="bg-slate-900 border border-slate-800 rounded-xl p-4">
              <div className="font-semibold">{t.name}</div>
              <div className="text-xs text-slate-500 mt-1">Team #{t.id}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
