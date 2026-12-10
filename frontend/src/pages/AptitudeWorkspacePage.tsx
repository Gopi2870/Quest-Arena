import { useEffect, useState } from "react";
import { Brain, CheckCircle2, Play } from "lucide-react";
import { apiRequest } from "../api/client";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { useAuth } from "../context/AuthContext";
import { Link } from "react-router-dom";

interface DomainItem {
  id: string;
  label: string;
  description: string;
}

interface PracticeQuestion {
  id: string;
  prompt: string;
  options: string[];
}

export function AptitudeWorkspacePage() {
  const { user } = useAuth();
  const [domains, setDomains] = useState<DomainItem[]>([]);
  const [selectedDomain, setSelectedDomain] = useState("numerical");
  const [sessionId, setSessionId] = useState<number | null>(null);
  const [questions, setQuestions] = useState<PracticeQuestion[]>([]);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<{ score: number; accuracy_percent: number; xp_earned: number } | null>(null);
  const [recs, setRecs] = useState<Array<{ domain: string; priority: string; recommended_difficulty: string; reason: string }>>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    void apiRequest<DomainItem[]>("/aptitude/domains").then(setDomains).catch(() => {});
  }, []);

  useEffect(() => {
    if (!user) return;
    void apiRequest<{ recommendations: Array<{ domain: string; priority: string; recommended_difficulty: string; reason: string }> }>(
      "/aptitude/recommendations/my"
    )
      .then((r) => setRecs(r.recommendations || []))
      .catch(() => {});
  }, [user, result]);

  const startSession = async () => {
    setError("");
    setResult(null);
    setAnswers({});
    try {
      const res = await apiRequest<{ session_id: number; questions: PracticeQuestion[] }>("/aptitude/practice/start", {
        method: "POST",
        body: JSON.stringify({ domain: selectedDomain, difficulty: "medium", question_count: 3 }),
      });
      setSessionId(res.session_id);
      setQuestions(res.questions);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start aptitude session");
    }
  };

  const submitSession = async () => {
    if (!sessionId) return;
    try {
      const res = await apiRequest<{ score: number; accuracy_percent: number; xp_earned: number }>(
        `/aptitude/practice/${sessionId}/submit`,
        {
          method: "POST",
          body: JSON.stringify({ answers, duration_seconds: 45 }),
        }
      );
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit aptitude answers");
    }
  };

  if (!user) {
    return (
      <Card>
        Please <Link to="/login" className="text-indigo-400 underline">sign in</Link> to start an Aptitude Practice Sprint.
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Brain className="w-6 h-6 text-indigo-400" />
          Aptitude Practice Workspace
        </h1>
        <p className="text-sm text-slate-400 mt-1">
          Sharpen numerical, logical, verbal, and analytical reasoning with adaptive timed sprints.
        </p>
      </div>

      {error && <div className="p-3 rounded-lg bg-rose-950/50 border border-rose-800 text-rose-200 text-sm">{error}</div>}

      <Card title="Select Aptitude Domain">
        <div className="flex flex-wrap items-center gap-3">
          <select
            value={selectedDomain}
            onChange={(e) => setSelectedDomain(e.target.value)}
            className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
          >
            {(domains.length > 0 ? domains : [{ id: "numerical", label: "Numerical Reasoning", description: "" }]).map(
              (d) => (
                <option key={d.id} value={d.id}>
                  {d.label || d.id}
                </option>
              )
            )}
          </select>
          <Button onClick={() => void startSession()}>
            <Play className="w-4 h-4 mr-1.5 inline" />
            Start Practice Sprint
          </Button>
        </div>
      </Card>

      {questions.length > 0 && (
        <Card title={`Active Sprint (#${sessionId})`}>
          <div className="space-y-4">
            {questions.map((q, idx) => (
              <div key={q.id || idx} className="p-4 rounded-lg bg-slate-950 border border-slate-800 space-y-2">
                <div className="text-sm font-medium text-slate-100">
                  {idx + 1}. {q.prompt}
                </div>
                <div className="grid sm:grid-cols-2 gap-2">
                  {(q.options || []).map((opt) => {
                    const qKey = String(q.id ?? idx);
                    const selected = answers[qKey] === opt;
                    return (
                      <button
                        key={opt}
                        type="button"
                        onClick={() => setAnswers((prev) => ({ ...prev, [qKey]: opt }))}
                        className={`text-left px-3 py-2 rounded-lg border text-xs transition ${
                          selected
                            ? "border-indigo-500 bg-indigo-950/60 text-indigo-200"
                            : "border-slate-800 bg-slate-900 text-slate-300 hover:border-slate-700"
                        }`}
                      >
                        {opt}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
            <Button onClick={() => void submitSession()}>
              <CheckCircle2 className="w-4 h-4 mr-1.5 inline" />
              Submit Sprint
            </Button>
          </div>
        </Card>
      )}

      {result && (
        <Card title="Sprint Results">
          <div className="flex flex-wrap gap-3 text-sm">
            <Badge tone="indigo">Score: {result.score}</Badge>
            <Badge tone="emerald">Accuracy: {result.accuracy_percent}%</Badge>
            <Badge tone="amber">+{result.xp_earned} XP</Badge>
          </div>
        </Card>
      )}

      {recs.length > 0 && (
        <Card title="Personalized Practice Recommendations">
          <div className="space-y-2 text-xs">
            {recs.map((r) => (
              <div key={r.domain} className="flex items-center justify-between p-2.5 rounded-lg bg-slate-950 border border-slate-800">
                <div>
                  <span className="font-semibold uppercase text-slate-200">{r.domain}</span>
                  <span className="text-slate-400 ml-2">{r.reason}</span>
                </div>
                <Badge tone={r.priority === "high" ? "rose" : "indigo"}>{r.recommended_difficulty}</Badge>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
