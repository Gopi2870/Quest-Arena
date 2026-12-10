import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Building2, Plus, BarChart3, Lock, Megaphone, Users } from "lucide-react";
import { apiRequest } from "../api/client";
import { Button } from "../components/ui/Button";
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

interface Cohort {
  id: number;
  name: string;
  description: string;
}

interface Announcement {
  id: number;
  title: string;
  body: string;
}

interface Department {
  id: number;
  name: string;
  description: string;
}

interface OrgLeaderboardRow {
  rank: number;
  user_id: number;
  username: string;
  xp: number;
  org_role: string;
}

export function OrganizationsPage() {
  const { user } = useAuth();
  const [orgs, setOrgs] = useState<Organization[]>([]);
  const [selectedOrg, setSelectedOrg] = useState<Organization | null>(null);
  const [analytics, setAnalytics] = useState<OrgAnalytics | null>(null);
  const [orgChallenges, setOrgChallenges] = useState<Array<{ id: number; title: string; category: string }>>([]);
  const [cohorts, setCohorts] = useState<Cohort[]>([]);
  const [announcements, setAnnouncements] = useState<Announcement[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [orgLeaderboard, setOrgLeaderboard] = useState<OrgLeaderboardRow[]>([]);
  const [campaigns, setCampaigns] = useState<Array<{ id: number; title: string; status: string }>>([]);
  const [auditLogs, setAuditLogs] = useState<Array<{ id: number; action: string; created_at: string }>>([]);
  const [campaignTitle, setCampaignTitle] = useState("");
  const [deptName, setDeptName] = useState("");
  const [inviteEmail, setInviteEmail] = useState("");
  const [name, setName] = useState("");
  const [inviteCode, setInviteCode] = useState("");
  const [chTitle, setChTitle] = useState("");
  const [cohortName, setCohortName] = useState("");
  const [annTitle, setAnnTitle] = useState("");
  const [annBody, setAnnBody] = useState("");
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
    const [an, chs, coh, anns, depts, lb, camps, logs] = await Promise.all([
      apiRequest<OrgAnalytics>(`/organizations/${org.id}/analytics`),
      apiRequest<Array<{ id: number; title: string; category: string }>>(`/organizations/${org.id}/challenges`),
      apiRequest<Cohort[]>(`/organizations/${org.id}/cohorts`),
      apiRequest<Announcement[]>(`/organizations/${org.id}/announcements`),
      apiRequest<Department[]>(`/organizations/${org.id}/departments`).catch(() => []),
      apiRequest<OrgLeaderboardRow[]>(`/organizations/${org.id}/leaderboard`).catch(() => []),
      apiRequest<Array<{ id: number; title: string; status: string }>>(`/organizations/v2/${org.id}/campaigns`).catch(() => []),
      apiRequest<Array<{ id: number; action: string; created_at: string }>>(`/organizations/v2/${org.id}/audit-logs`).catch(() => []),
    ]);
    setAnalytics(an);
    setOrgChallenges(chs);
    setCohorts(coh);
    setAnnouncements(anns);
    setDepartments(depts);
    setOrgLeaderboard(lb);
    setCampaigns(camps);
    setAuditLogs(logs);
  };

  const handleCreateDepartment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedOrg || !deptName.trim()) return;
    await apiRequest(`/organizations/${selectedOrg.id}/departments`, {
      method: "POST",
      body: JSON.stringify({ name: deptName.trim() }),
    });
    setDeptName("");
    await selectOrg(selectedOrg);
  };

  const handleSendInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedOrg || !inviteEmail.trim()) return;
    const res = await apiRequest<{ token: string }>(`/organizations/${selectedOrg.id}/invitations`, {
      method: "POST",
      body: JSON.stringify({ invited_email: inviteEmail.trim(), role: "member" }),
    });
    setInviteEmail("");
    setMessage(`Invitation token issued: ${res.token}`);
  };

  const handleCreateCampaign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedOrg || !campaignTitle.trim()) return;
    await apiRequest(`/organizations/v2/${selectedOrg.id}/campaigns`, {
      method: "POST",
      body: JSON.stringify({ title: campaignTitle.trim(), challenge_ids: [] }),
    });
    setCampaignTitle("");
    await selectOrg(selectedOrg);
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

  const handleCreateCohort = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedOrg) return;
    await apiRequest(`/organizations/${selectedOrg.id}/cohorts`, {
      method: "POST",
      body: JSON.stringify({ name: cohortName }),
    });
    setCohortName("");
    await selectOrg(selectedOrg);
  };

  const handleCreateAnnouncement = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedOrg) return;
    await apiRequest(`/organizations/${selectedOrg.id}/announcements`, {
      method: "POST",
      body: JSON.stringify({ title: annTitle, body: annBody }),
    });
    setAnnTitle("");
    setAnnBody("");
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
        <p className="text-slate-400 text-sm">Manage private competitions, cohorts, announcements, and analytics.</p>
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
        <div className="bg-slate-900 border border-indigo-500/40 rounded-2xl p-6 space-y-6">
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

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 pt-4 border-t border-slate-800">
            <div className="space-y-3">
              <h3 className="font-semibold flex items-center gap-2 text-sm">
                <Users className="w-4 h-4 text-indigo-400" /> Cohorts ({cohorts.length})
              </h3>
              <form onSubmit={handleCreateCohort} className="flex gap-2">
                <input
                  type="text"
                  required
                  placeholder="Cohort name"
                  value={cohortName}
                  onChange={(e) => setCohortName(e.target.value)}
                  className="flex-1 px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-sm"
                />
                <Button type="submit" size="sm">Add Cohort</Button>
              </form>
              {cohorts.map((c) => (
                <div key={c.id} className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 text-sm">
                  {c.name}
                </div>
              ))}
            </div>

            <div className="space-y-3">
              <h3 className="font-semibold flex items-center gap-2 text-sm">
                <Megaphone className="w-4 h-4 text-amber-400" /> Announcements ({announcements.length})
              </h3>
              <form onSubmit={handleCreateAnnouncement} className="space-y-2">
                <input
                  type="text"
                  required
                  placeholder="Announcement title"
                  value={annTitle}
                  onChange={(e) => setAnnTitle(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-sm"
                />
                <div className="flex gap-2">
                  <input
                    type="text"
                    required
                    placeholder="Message..."
                    value={annBody}
                    onChange={(e) => setAnnBody(e.target.value)}
                    className="flex-1 px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-sm"
                  />
                  <Button type="submit" size="sm" variant="secondary">Broadcast</Button>
                </div>
              </form>
              {announcements.map((a) => (
                <div key={a.id} className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 text-sm">
                  <div className="font-semibold">{a.title}</div>
                  <div className="text-xs text-slate-400">{a.body}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pt-4 border-t border-slate-800">
            <div className="space-y-3">
              <h3 className="font-semibold text-sm">Departments ({departments.length})</h3>
              <form onSubmit={handleCreateDepartment} className="flex gap-2">
                <input
                  type="text"
                  placeholder="Department name..."
                  value={deptName}
                  onChange={(e) => setDeptName(e.target.value)}
                  className="flex-1 px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-sm"
                />
                <Button type="submit" size="sm">Add Dept</Button>
              </form>
              {departments.map((d) => (
                <div key={d.id} className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 text-sm">
                  <div className="font-semibold">{d.name}</div>
                </div>
              ))}
            </div>

            <div className="space-y-3">
              <h3 className="font-semibold text-sm">Invite Member & Org Rankings</h3>
              <form onSubmit={handleSendInvite} className="flex gap-2">
                <input
                  type="email"
                  placeholder="member@company.com"
                  value={inviteEmail}
                  onChange={(e) => setInviteEmail(e.target.value)}
                  className="flex-1 px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-sm"
                />
                <Button type="submit" size="sm" variant="secondary">Invite</Button>
              </form>
              {orgLeaderboard.slice(0, 5).map((row) => (
                <div key={row.user_id} className="flex items-center justify-between p-2 rounded-lg bg-slate-950 border border-slate-800 text-xs">
                  <span>#{row.rank} {row.username} ({row.org_role})</span>
                  <span className="font-bold text-indigo-300">{row.xp} XP</span>
                </div>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pt-4 border-t border-slate-800">
            <div className="space-y-3">
              <h3 className="font-semibold text-sm">Assessment Campaigns ({campaigns.length})</h3>
              <form onSubmit={handleCreateCampaign} className="flex gap-2">
                <input
                  type="text"
                  placeholder="Campaign title..."
                  value={campaignTitle}
                  onChange={(e) => setCampaignTitle(e.target.value)}
                  className="flex-1 px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-sm"
                />
                <Button type="submit" size="sm">Launch Campaign</Button>
              </form>
              {campaigns.map((c) => (
                <div key={c.id} className="flex items-center justify-between p-2.5 rounded-lg bg-slate-950 border border-slate-800 text-xs">
                  <span className="font-semibold">{c.title}</span>
                  <span className="uppercase text-emerald-400">{c.status}</span>
                </div>
              ))}
            </div>

            <div className="space-y-3">
              <h3 className="font-semibold text-sm">Organization Audit Logs ({auditLogs.length})</h3>
              {auditLogs.slice(0, 5).map((log) => (
                <div key={log.id} className="flex items-center justify-between p-2 rounded-lg bg-slate-950 border border-slate-800 text-xs">
                  <span className="font-mono text-slate-200">{log.action}</span>
                  <span className="text-slate-500">{new Date(log.created_at).toLocaleDateString()}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
