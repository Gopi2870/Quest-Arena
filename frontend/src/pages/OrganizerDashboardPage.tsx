import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { FolderKanban, Plus } from "lucide-react";
import { apiRequest } from "../api/client";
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

export function OrganizerDashboardPage() {
  const [overview, setOverview] = useState<Overview | null>(null);

  useEffect(() => {
    void apiRequest<Overview>("/evaluator/organizer/overview").then(setOverview).catch(() => {});
  }, []);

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
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
