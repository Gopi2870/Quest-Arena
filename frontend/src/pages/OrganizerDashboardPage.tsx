import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Copy, FolderKanban, History, Plus } from "lucide-react";
import { apiRequest } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { EmptyState } from "../components/ui/EmptyState";

interface OrganizerChallenge {
  id: number;
  title: string;
  category: string;
  difficulty: string;
  xp_reward: number;
  total_submissions: number;
  unique_participants: number;
  pass_rate_percent: number;
  average_score: number;
}

interface Overview {
  challenges_count: number;
  total_submissions: number;
  challenges: OrganizerChallenge[];
}

interface ChallengeTemplateItem {
  id: number;
  name: string;
  category: string;
  difficulty: string;
  description: string;
  max_xp: number;
}

export function OrganizerDashboardPage() {
  const [overview, setOverview] = useState<Overview | null>(null);
  const [templates, setTemplates] = useState<ChallengeTemplateItem[]>([]);
  const [tplName, setTplName] = useState("");
  const [tplCategory, setTplCategory] = useState("coding");
  const [tplDesc, setTplDesc] = useState("");
  const [funnel, setFunnel] = useState<{
    challenge_id: number;
    title: string;
    registered_count: number;
    submitted_users_count: number;
    passed_users_count: number;
    drop_off_rate_percent: number;
  } | null>(null);
  const [notice, setNotice] = useState("");

  const loadData = async () => {
    const [ov, tpls] = await Promise.all([
      apiRequest<Overview>("/evaluator/organizer/overview"),
      apiRequest<ChallengeTemplateItem[]>("/challenges/templates"),
    ]);
    setOverview(ov);
    setTemplates(tpls);
  };

  useEffect(() => {
    void loadData().catch(() => {});
  }, []);

  const handleCreateTemplate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!tplName.trim()) return;
    await apiRequest("/challenges/templates", {
      method: "POST",
      body: JSON.stringify({
        name: tplName.trim(),
        category: tplCategory,
        difficulty: "medium",
        description: tplDesc.trim(),
      }),
    });
    setTplName("");
    setTplDesc("");
    setNotice("Challenge template saved.");
    await loadData();
  };

  const handleInstantiate = async (tpl: ChallengeTemplateItem) => {
    const res = await apiRequest<{ title: string; version_number: number }>(
      `/challenges/templates/${tpl.id}/instantiate`,
      {
        method: "POST",
        body: JSON.stringify({ title: `${tpl.name} Edition`, publish: true }),
      }
    );
    setNotice(`Instantiated "${res.title}" (v${res.version_number}).`);
    await loadData();
  };

  const handleSnapshotVersion = async (challengeId: number) => {
    const res = await apiRequest<{ version_number: number }>(`/challenges/${challengeId}/versions`, {
      method: "POST",
      body: JSON.stringify({ change_summary: "Organizer studio snapshot" }),
    });
    setNotice(`Saved challenge version v${res.version_number}.`);
  };

  const handleLoadFunnel = async (challengeId: number) => {
    const res = await apiRequest<{
      challenge_id: number;
      title: string;
      registered_count: number;
      submitted_users_count: number;
      passed_users_count: number;
      drop_off_rate_percent: number;
    }>(`/analytics/v2/organizer/challenges/${challengeId}/funnel`);
    setFunnel(res);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <FolderKanban className="w-6 h-6 text-indigo-400" /> Organizer Studio
          </h1>
          <p className="text-slate-400 text-sm">Track participation, pass rates, and scores across your created quests.</p>
        </div>
        <Link to="/challenges">
          <Button>
            <Plus className="w-4 h-4" /> Create Quest
          </Button>
        </Link>
      </div>

      {notice && <Alert tone="success">{notice}</Alert>}

      {overview && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <Card>
            <div className="text-xs text-slate-400">Created Quests</div>
            <div className="text-2xl font-bold mt-1">{overview.challenges_count}</div>
          </Card>
          <Card>
            <div className="text-xs text-slate-400">Total Submissions</div>
            <div className="text-2xl font-bold mt-1">{overview.total_submissions}</div>
          </Card>
        </div>
      )}

      {!overview || overview.challenges.length === 0 ? (
        <EmptyState title="No quests created yet" description="Create a challenge to monitor participant metrics here." />
      ) : (
        <div className="space-y-3">
          {overview.challenges.map((ch) => (
            <Card key={ch.id}>
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <Badge tone="indigo">{ch.category}</Badge>
                    <Badge>{ch.difficulty}</Badge>
                  </div>
                  <Link to={`/challenges/${ch.id}`} className="font-semibold text-lg hover:text-indigo-300">
                    {ch.title}
                  </Link>
                </div>
                <div className="flex gap-6 text-sm">
                  <div>
                    <div className="text-xs text-slate-400">Participants</div>
                    <div className="font-bold">{ch.unique_participants}</div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-400">Pass Rate</div>
                    <div className="font-bold text-emerald-400">{ch.pass_rate_percent}%</div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-400">Avg Score</div>
                    <div className="font-bold text-indigo-300">{ch.average_score}</div>
                  </div>
                  <Button size="sm" variant="secondary" onClick={() => void handleLoadFunnel(ch.id)}>
                    Funnel
                  </Button>
                  <Button size="sm" variant="secondary" onClick={() => void handleSnapshotVersion(ch.id)}>
                    <History className="w-3.5 h-3.5" /> Snapshot
                  </Button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      {funnel && (
        <Card title={`Challenge Funnel: ${funnel.title}`} subtitle="Persisted registration-to-pass conversion">
          <div className="flex flex-wrap gap-6 text-sm">
            <div>
              <span className="text-slate-400">Registered:</span> <span className="font-bold">{funnel.registered_count}</span>
            </div>
            <div>
              <span className="text-slate-400">Submitted:</span> <span className="font-bold">{funnel.submitted_users_count}</span>
            </div>
            <div>
              <span className="text-slate-400">Passed:</span> <span className="font-bold text-emerald-400">{funnel.passed_users_count}</span>
            </div>
            <div>
              <span className="text-slate-400">Drop-off:</span> <span className="font-bold text-amber-400">{funnel.drop_off_rate_percent}%</span>
            </div>
          </div>
        </Card>
      )}

      <Card title="Challenge Templates" subtitle="Save reusable blueprints and launch new quests in one click.">
        <form onSubmit={handleCreateTemplate} className="grid grid-cols-1 md:grid-cols-4 gap-2 mb-4">
          <input
            type="text"
            value={tplName}
            onChange={(e) => setTplName(e.target.value)}
            placeholder="Template name"
            className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
            required
          />
          <select
            value={tplCategory}
            onChange={(e) => setTplCategory(e.target.value)}
            className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
          >
            <option value="coding">Coding</option>
            <option value="quiz">Quiz</option>
            <option value="aptitude">Aptitude</option>
            <option value="design">Design</option>
          </select>
          <input
            type="text"
            value={tplDesc}
            onChange={(e) => setTplDesc(e.target.value)}
            placeholder="Default description"
            className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
          />
          <Button type="submit" size="sm">Save Template</Button>
        </form>
        <div className="space-y-2">
          {templates.map((tpl) => (
            <div key={tpl.id} className="flex items-center justify-between p-3 rounded-lg bg-slate-950 border border-slate-800 text-sm">
              <div>
                <span className="font-semibold">{tpl.name}</span>{" "}
                <Badge tone="indigo">{tpl.category}</Badge>{" "}
                <span className="text-xs text-slate-400">{tpl.description}</span>
              </div>
              <Button size="sm" variant="secondary" onClick={() => void handleInstantiate(tpl)}>
                <Copy className="w-3.5 h-3.5" /> Launch Quest
              </Button>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
