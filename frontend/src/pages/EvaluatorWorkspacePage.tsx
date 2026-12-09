import { useEffect, useState } from "react";
import { ClipboardCheck, ExternalLink } from "lucide-react";
import { apiRequest } from "../api/client";
import { Alert } from "../components/ui/Alert";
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

export function EvaluatorWorkspacePage() {
  const [items, setItems] = useState<PendingDesign[]>([]);
  const [selected, setSelected] = useState<PendingDesign | null>(null);
  const [usability, setUsability] = useState(8);
  const [visuals, setVisuals] = useState(8);
  const [creativity, setCreativity] = useState(8);
  const [comments, setComments] = useState("");
  const [notice, setNotice] = useState("");

  const load = async () => {
    const data = await apiRequest<PendingDesign[]>("/evaluator/pending-designs");
    setItems(data);
  };

  useEffect(() => {
    void load().catch(() => {});
  }, []);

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
              </div>
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
