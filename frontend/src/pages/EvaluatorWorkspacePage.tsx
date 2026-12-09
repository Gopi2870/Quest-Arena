import { useEffect, useState } from "react";
import { ClipboardCheck, ExternalLink } from "lucide-react";
import { apiRequest } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { EmptyState } from "../components/ui/EmptyState";

interface PendingDesign {
  submission_id: number;
  challenge_id: number;
  challenge_title: string;
  user_id: number;
  payload: { design_url?: string; notes?: string };
  submitted_at: string;
}

interface DesignAssetItem {
  id: number;
  version_number: number;
  file_name: string;
  mime_type: string;
  asset_url: string;
}

interface AssignmentItem {
  assignment_id: number;
  submission_id: number;
  challenge_title: string;
  status: string;
}

export function EvaluatorWorkspacePage() {
  const [items, setItems] = useState<PendingDesign[]>([]);
  const [assignments, setAssignments] = useState<AssignmentItem[]>([]);
  const [selected, setSelected] = useState<PendingDesign | null>(null);
  const [assets, setAssets] = useState<DesignAssetItem[]>([]);
  const [usability, setUsability] = useState(8);
  const [visuals, setVisuals] = useState(8);
  const [creativity, setCreativity] = useState(8);
  const [comments, setComments] = useState("");
  const [revisionReason, setRevisionReason] = useState("");
  const [notice, setNotice] = useState("");

  const load = async () => {
    const [data, assigned] = await Promise.all([
      apiRequest<PendingDesign[]>("/evaluator/pending-designs"),
      apiRequest<AssignmentItem[]>("/designs/assignments/my").catch(() => []),
    ]);
    setItems(data);
    setAssignments(assigned);
  };

  useEffect(() => {
    void load().catch(() => {});
  }, []);

  useEffect(() => {
    if (!selected) {
      setAssets([]);
      return;
    }
    void apiRequest<DesignAssetItem[]>(`/designs/submissions/${selected.submission_id}/assets`)
      .then(setAssets)
      .catch(() => setAssets([]));
  }, [selected]);

  const handleRequestRevision = async () => {
    if (!selected || !revisionReason.trim()) return;
    await apiRequest(`/designs/submissions/${selected.submission_id}/revision-request`, {
      method: "POST",
      body: JSON.stringify({ reason: revisionReason.trim(), checklist: ["Address evaluator feedback"] }),
    });
    setNotice(`Revision requested for submission #${selected.submission_id}.`);
    setRevisionReason("");
    await load();
  };

  const submitReview = async () => {
    if (!selected) return;
    await apiRequest(`/assessments/design/${selected.submission_id}/reviews`, {
      method: "POST",
      body: JSON.stringify({
        rubric_scores: { usability, visuals, creativity },
        comments,
      }),
    });
    setNotice(`Reviewed submission #${selected.submission_id}!`);
    setSelected(null);
    setComments("");
    await load();
  };

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <ClipboardCheck className="w-6 h-6 text-indigo-400" /> Evaluator Workspace
        </h1>
        <p className="text-slate-400 text-sm">Review pending design submissions with structured rubrics.</p>
      </div>

      {notice && <Alert tone="success">{notice}</Alert>}

      {items.length === 0 ? (
        <EmptyState title="Queue Clear" description="No pending design submissions awaiting your review." />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="space-y-3">
            {items.map((item) => (
              <Card key={item.submission_id}>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="text-xs text-indigo-400">Submission #{item.submission_id}</div>
                    <div className="font-semibold mt-0.5">{item.challenge_title}</div>
                    {item.payload.design_url && (
                      <a
                        href={item.payload.design_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-xs text-sky-400 hover:underline mt-1"
                      >
                        Open Design <ExternalLink className="w-3 h-3" />
                      </a>
                    )}
                    {item.payload.notes && <p className="text-xs text-slate-400 mt-1">{item.payload.notes}</p>}
                  </div>
                  <Button size="sm" onClick={() => setSelected(item)}>
                    Evaluate
                  </Button>
                </div>
              </Card>
            ))}
          </div>

          {selected && (
            <Card title={`Scoring Submission #${selected.submission_id}`} subtitle={selected.challenge_title}>
              <div className="space-y-4 text-sm">
                <label className="block">
                  Usability ({usability}/10)
                  <input
                    type="range"
                    min={1}
                    max={10}
                    value={usability}
                    onChange={(e) => setUsability(Number(e.target.value))}
                    className="w-full"
                  />
                </label>
                <label className="block">
                  Visual Hierarchy ({visuals}/10)
                  <input
                    type="range"
                    min={1}
                    max={10}
                    value={visuals}
                    onChange={(e) => setVisuals(Number(e.target.value))}
                    className="w-full"
                  />
                </label>
                <label className="block">
                  Creativity ({creativity}/10)
                  <input
                    type="range"
                    min={1}
                    max={10}
                    value={creativity}
                    onChange={(e) => setCreativity(Number(e.target.value))}
                    className="w-full"
                  />
                </label>
                <textarea
                  rows={3}
                  placeholder="Constructive rubric feedback..."
                  value={comments}
                  onChange={(e) => setComments(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700"
                />
                <Button onClick={() => void submitReview()}>Publish Rubric Score</Button>

                {assets.length > 0 && (
                  <div className="pt-3 border-t border-slate-800 space-y-1.5 text-xs">
                    <div className="font-semibold text-slate-300">Uploaded Asset Versions</div>
                    {assets.map((a) => (
                      <div key={a.id} className="flex items-center justify-between">
                        <span>v{a.version_number} • {a.file_name} ({a.mime_type})</span>
                        <a href={a.asset_url} target="_blank" rel="noreferrer" className="text-sky-400 hover:underline">
                          View
                        </a>
                      </div>
                    ))}
                  </div>
                )}

                <div className="pt-3 border-t border-slate-800 space-y-2">
                  <input
                    type="text"
                    placeholder="Revision request reason..."
                    value={revisionReason}
                    onChange={(e) => setRevisionReason(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs"
                  />
                  <Button variant="secondary" size="sm" onClick={() => void handleRequestRevision()}>
                    Request Revision
                  </Button>
                </div>
              </div>
            </Card>
          )}
        </div>
      )}

      {assignments.length > 0 && (
        <Card title="My Assigned Reviews">
          <div className="space-y-2 text-xs">
            {assignments.map((a) => (
              <div key={a.assignment_id} className="flex items-center justify-between p-2.5 rounded-lg bg-slate-950 border border-slate-800">
                <span>Submission #{a.submission_id} • {a.challenge_title}</span>
                <Badge tone="indigo">{a.status}</Badge>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
