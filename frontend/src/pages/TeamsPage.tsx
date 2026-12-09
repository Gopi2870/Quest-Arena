import React, { useEffect, useState } from "react";
import { Users, Plus, KeyRound, MessageSquare, Send, Trophy } from "lucide-react";
import { apiRequest } from "../api/client";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { useAuth } from "../context/AuthContext";

interface Team {
  id: number;
  name: string;
  invite_code: string;
  captain_id: number;
}

interface TeamMember {
  user_id: number;
  username: string;
  level: number;
  xp: number;
  is_captain: boolean;
}

interface TeamMessage {
  id: number;
  username: string;
  body: string;
  created_at: string;
}

interface TeamLeaderboardRow {
  rank: number;
  team_id: number;
  team_name: string;
  member_count: number;
  total_xp: number;
}

interface JoinRequestItem {
  id: number;
  user_id: number;
  username: string;
  xp: number;
  message: string;
  status: string;
}

export function TeamsPage() {
  const { user } = useAuth();
  const [teams, setTeams] = useState<Team[]>([]);
  const [myTeams, setMyTeams] = useState<Team[]>([]);
  const [leaderboard, setLeaderboard] = useState<TeamLeaderboardRow[]>([]);
  const [joinRequests, setJoinRequests] = useState<JoinRequestItem[]>([]);
  const [selectedTeam, setSelectedTeam] = useState<Team | null>(null);
  const [members, setMembers] = useState<TeamMember[]>([]);
  const [messages, setMessages] = useState<TeamMessage[]>([]);
  const [chatInput, setChatInput] = useState("");
  const [teamName, setTeamName] = useState("");
  const [inviteCode, setInviteCode] = useState("");
  const [message, setMessage] = useState("");

  const load = async () => {
    const [all, lb] = await Promise.all([
      apiRequest<Team[]>("/teams"),
      apiRequest<TeamLeaderboardRow[]>("/teams/leaderboard").catch(() => []),
    ]);
    setTeams(all);
    setLeaderboard(lb);
    if (user) {
      const mine = await apiRequest<Team[]>("/teams/my");
      setMyTeams(mine);
    }
  };

  useEffect(() => {
    void load().catch(() => {});
  }, [user]);

  const openTeam = async (t: Team) => {
    setSelectedTeam(t);
    const m = await apiRequest<TeamMember[]>(`/teams/${t.id}/members`);
    setMembers(m);
    if (user) {
      try {
        const msgs = await apiRequest<TeamMessage[]>(`/teams/${t.id}/messages`);
        setMessages(msgs);
      } catch {
        setMessages([]);
      }
      if (t.captain_id === user.id) {
        const reqs = await apiRequest<JoinRequestItem[]>(`/teams/${t.id}/join-requests`).catch(() => []);
        setJoinRequests(reqs);
      } else {
        setJoinRequests([]);
      }
    }
  };

  const handleRequestJoin = async (teamId: number) => {
    await apiRequest(`/teams/${teamId}/join-requests`, {
      method: "POST",
      body: JSON.stringify({ message: "Would love to collaborate in tournaments!" }),
    });
    setMessage("Join request sent to squad captain!");
  };

  const handleReviewJoin = async (reqId: number, approve: boolean) => {
    if (!selectedTeam) return;
    await apiRequest(`/teams/${selectedTeam.id}/join-requests/${reqId}/review`, {
      method: "POST",
      body: JSON.stringify({ approve }),
    });
    await openTeam(selectedTeam);
    await load();
  };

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

  const handleSendChat = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedTeam || !chatInput.trim()) return;
    await apiRequest(`/teams/${selectedTeam.id}/messages`, {
      method: "POST",
      body: JSON.stringify({ body: chatInput }),
    });
    setChatInput("");
    await openTeam(selectedTeam);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Users className="w-6 h-6 text-indigo-400" /> Teams
        </h1>
        <p className="text-slate-400 text-sm">Form squads, coordinate strategy in team chat, and enter tournaments.</p>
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
              <div
                key={t.id}
                onClick={() => void openTeam(t)}
                className="bg-slate-900 border border-indigo-500/30 hover:border-indigo-400 rounded-xl p-4 cursor-pointer"
              >
                <div className="font-semibold">{t.name}</div>
                <div className="text-xs text-slate-400 mt-1">
                  Invite Code: <span className="font-mono text-indigo-300">{t.invite_code}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {selectedTeam && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card title={`${selectedTeam.name} — Roster`}>
            <div className="space-y-2 text-sm">
              {members.map((m) => (
                <div key={m.user_id} className="flex items-center justify-between p-2.5 rounded-lg bg-slate-950 border border-slate-800">
                  <span>
                    {m.username} {m.is_captain && <Badge tone="amber">Captain</Badge>}
                  </span>
                  <span className="text-xs text-slate-400">Lvl {m.level} • {m.xp} XP</span>
                </div>
              ))}
            </div>
          </Card>

          <Card title="Squad Chat" actions={<MessageSquare className="w-4 h-4 text-indigo-400" />}>
            <div className="space-y-2 max-h-48 overflow-y-auto mb-3 text-sm">
              {messages.map((msg) => (
                <div key={msg.id} className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">
                  <span className="font-semibold text-indigo-300">{msg.username}: </span>
                  <span className="text-slate-200">{msg.body}</span>
                </div>
              ))}
            </div>
            {user && (
              <form onSubmit={handleSendChat} className="flex gap-2">
                <input
                  type="text"
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                  placeholder="Message your squad..."
                  className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
                />
                <Button type="submit" size="sm">
                  <Send className="w-3.5 h-3.5" />
                </Button>
              </form>
            )}
          </Card>
        </div>
      )}

      <div>
        <h2 className="font-semibold text-lg mb-3">All Teams ({teams.length})</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {teams.map((t) => (
            <div key={t.id} className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex items-center justify-between gap-3">
              <div>
                <div className="font-semibold">{t.name}</div>
                <div className="text-xs text-slate-500 mt-1">Team #{t.id}</div>
              </div>
              {user && !myTeams.some((m) => m.id === t.id) && (
                <Button size="sm" variant="secondary" onClick={() => void handleRequestJoin(t.id)}>
                  Request Join
                </Button>
              )}
            </div>
          ))}
        </div>
      </div>

      {joinRequests.filter((r) => r.status === "pending").length > 0 && selectedTeam && (
        <Card title={`Pending Join Requests (${selectedTeam.name})`}>
          <div className="space-y-2 text-xs">
            {joinRequests
              .filter((r) => r.status === "pending")
              .map((r) => (
                <div key={r.id} className="flex items-center justify-between p-2.5 rounded-lg bg-slate-950 border border-slate-800">
                  <span>
                    <strong>{r.username}</strong> ({r.xp} XP) — {r.message || "No message"}
                  </span>
                  <div className="flex gap-2">
                    <Button size="sm" onClick={() => void handleReviewJoin(r.id, true)}>Approve</Button>
                    <Button size="sm" variant="secondary" onClick={() => void handleReviewJoin(r.id, false)}>Reject</Button>
                  </div>
                </div>
              ))}
          </div>
        </Card>
      )}

      {leaderboard.length > 0 && (
        <Card title="Squad Leaderboard" actions={<Trophy className="w-4 h-4 text-amber-400" />}>
          <div className="space-y-2 text-xs">
            {leaderboard.map((row) => (
              <div key={row.team_id} className="flex items-center justify-between p-2.5 rounded-lg bg-slate-950 border border-slate-800">
                <span>
                  #{row.rank} <strong>{row.team_name}</strong> ({row.member_count} members)
                </span>
                <Badge tone="indigo">{row.total_xp} XP</Badge>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
