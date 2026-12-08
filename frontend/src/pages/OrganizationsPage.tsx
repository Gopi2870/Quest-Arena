import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Building2, Plus, BarChart3, Lock } from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";

interface Organization {
  id: number;
  name: string;
  description: string;
  invite_code: string;
}

interface OrgAnalytics {
  member_count: number;
  private_challenges_count: number;
  total_submissions: number;
  pass_rate_percent: number;
  top_performers: Array<{ username: string; xp: number; level: number }>;
}

export function OrganizationsPage() {
  const { user } = useAuth();
  const [orgs, setOrgs] = useState<Organization[]>([]);
  const [selectedOrg, setSelectedOrg] = useState<Organization | null>(null);
  const [analytics, setAnalytics] = useState<OrgAnalytics | null>(null);
  const [orgChallenges, setOrgChallenges] = useState<Array<{ id: number; title: string; category: string }>>([]);
  const [name, setName] = useState("");
  const [inviteCode, setInviteCode] = useState("");
  const [chTitle, setChTitle] = useState("");
  const [message, setMessage] = useState("");

  const loadOrgs = async () => {
    if (!user) return;
    const data = await apiRequest<Organization[]>("/organizations/my");
    setOrgs(data);
  };

  useEffect(() => {
    void loadOrgs().catch(() => {});
  }, [user]);

  const selectOrg = async (org: Organization) => {
    setSelectedOrg(org);
    const [an, chs] = await Promise.all([
      apiRequest<OrgAnalytics>(`/organizations/${org.id}/analytics`),
      apiRequest<Array<{ id: number; title: string; category: string }>>(`/organizations/${org.id}/challenges`),
    ]);
    setAnalytics(an);
    setOrgChallenges(chs);
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    const org = await apiRequest<Organization>("/organizations", {
      method: "POST",
      body: JSON.stringify({ name }),
    });
    setName("");
    setMessage(`Organization "${org.name}" created! Invite code: ${org.invite_code}`);
    await loadOrgs();
  };

  const handleJoin = async (e: React.FormEvent) => {
    e.preventDefault();
    const org = await apiRequest<Organization>("/organizations/join", {
      method: "POST",
      body: JSON.stringify({ invite_code: inviteCode }),
    });
    setInviteCode("");
    setMessage(`Joined "${org.name}"!`);
    await loadOrgs();
  };

  const handleCreatePrivateChallenge = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedOrg) return;
    await apiRequest(`/organizations/${selectedOrg.id}/challenges`, {
      method: "POST",
      body: JSON.stringify({
        title: chTitle,
        description: `Private assessment for ${selectedOrg.name}`,
        category: "coding",
      }),
    });
    setChTitle("");
    await selectOrg(selectedOrg);
  };

  if (!user) {
    return (
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 text-slate-300">
        Please <Link to="/login" className="text-indigo-400 underline">sign in</Link> to access Organization Portals.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Building2 className="w-6 h-6 text-indigo-400" /> Organization Ecosystem
        </h1>
        <p className="text-slate-400 text-sm">Manage private competitions, cohorts, and organization analytics.</p>
      </div>

      {message && <div className="p-3 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-sm">{message}</div>}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <form onSubmit={handleCreate} className="bg-slate-900 border border-slate-800 rounded-xl p-5 flex gap-2">
          <input
            type="text"
            required
            placeholder="New organization name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
          />
          <button type="submit" className="flex items-center gap-1 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium">
            <Plus className="w-4 h-4" /> Create
          </button>
        </form>

        <form onSubmit={handleJoin} className="bg-slate-900 border border-slate-800 rounded-xl p-5 flex gap-2">
          <input
            type="text"
            required
            placeholder="Org invite code (e.g. ORG-...)"
            value={inviteCode}
            onChange={(e) => setInviteCode(e.target.value)}
            className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
          />
          <button type="submit" className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-sm font-medium">
            Join Org
          </button>
        </form>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {orgs.map((o) => (
          <div
            key={o.id}
            onClick={() => void selectOrg(o)}
            className="bg-slate-900 border border-slate-800 hover:border-indigo-500/50 rounded-xl p-4 cursor-pointer"
          >
            <div className="font-semibold">{o.name}</div>
            <div className="text-xs text-slate-400 mt-1">
              Invite: <span className="font-mono text-indigo-300">{o.invite_code}</span>
            </div>
          </div>
        ))}
      </div>

      {selectedOrg && analytics && (
        <div className="bg-slate-900 border border-indigo-500/40 rounded-2xl p-6 space-y-5">
          <h2 className="text-xl font-bold flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-indigo-400" /> {selectedOrg.name} — Analytics
          </h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
              <div className="text-slate-400 text-xs">Members</div>
              <div className="text-xl font-bold">{analytics.member_count}</div>
            </div>
            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
              <div className="text-slate-400 text-xs">Private Challenges</div>
              <div className="text-xl font-bold">{analytics.private_challenges_count}</div>
            </div>
            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
              <div className="text-slate-400 text-xs">Submissions</div>
              <div className="text-xl font-bold">{analytics.total_submissions}</div>
            </div>
            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
              <div className="text-slate-400 text-xs">Pass Rate</div>
              <div className="text-xl font-bold text-emerald-400">{analytics.pass_rate_percent}%</div>
            </div>
          </div>

          <form onSubmit={handleCreatePrivateChallenge} className="flex gap-2">
            <input
              type="text"
              required
              placeholder="New private challenge title..."
              value={chTitle}
              onChange={(e) => setChTitle(e.target.value)}
              className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
            />
            <button type="submit" className="flex items-center gap-1 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium">
              <Lock className="w-3.5 h-3.5" /> Add Private Challenge
            </button>
          </form>

          {orgChallenges.length > 0 && (
            <div className="space-y-2">
              {orgChallenges.map((c) => (
                <Link
                  key={c.id}
                  to={`/challenges/${c.id}`}
                  className="block p-3 rounded-lg bg-slate-950 border border-slate-800 hover:border-indigo-500/40 text-sm"
                >
                  {c.title} <span className="text-xs text-slate-400 capitalize">({c.category})</span>
                </Link>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
