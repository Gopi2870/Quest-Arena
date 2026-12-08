import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";
import type { Challenge } from "./ChallengesPage";

interface Submission {
  id: number;
  score: number;
  max_score: number;
  passed: boolean;
  status: string;
  attempt_number: number;
  feedback: Record<string, unknown>;
  submitted_at: string;
}

export function ChallengeDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const [challenge, setChallenge] = useState<Challenge | null>(null);
  const [submissions, setSubmissions] = useState<Submission[]>([]);
  const [registered, setRegistered] = useState(false);
  const [message, setMessage] = useState("");
  const [code, setCode] = useState("def solve():\n    return 42\n");
  const [designUrl, setDesignUrl] = useState("");

  useEffect(() => {
    if (!id) return;
    void apiRequest<Challenge>(`/challenges/${id}`).then(setChallenge).catch(() => {});
    if (user) {
      void apiRequest<Submission[]>(`/challenges/${id}/submissions`).then(setSubmissions).catch(() => {});
    }
  }, [id, user]);

  const handleRegister = async () => {
    if (!id) return;
    await apiRequest(`/challenges/${id}/register`, { method: "POST" });
    setRegistered(true);
    setMessage("Enrolled in challenge!");
  };

  const handleSubmit = async () => {
    if (!id || !challenge) return;
    const payload =
      challenge.category === "coding"
        ? { language: "python", code }
        : challenge.category === "design"
          ? { design_url: designUrl, notes: "Submitted via QuestArena" }
          : { answers: {} };

    const sub = await apiRequest<Submission>(`/challenges/${id}/submissions`, {
      method: "POST",
      body: JSON.stringify({ payload }),
    });
    setSubmissions((prev) => [sub, ...prev]);
    setMessage(`Submission #${sub.attempt_number} recorded (${sub.status})`);
  };

  if (!challenge) {
    return <div className="text-slate-400">Loading challenge...</div>;
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
        <div className="flex items-center justify-between gap-4 mb-3">
          <span className="text-xs uppercase tracking-wider px-2.5 py-1 rounded-full bg-indigo-500/20 text-indigo-300">
            {challenge.category} • {challenge.difficulty}
          </span>
          <span className="text-sm text-amber-400 font-semibold">{challenge.xp_reward} XP</span>
        </div>
        <h1 className="text-2xl font-bold mb-2">{challenge.title}</h1>
        <p className="text-slate-300 whitespace-pre-line">{challenge.description}</p>

        {user && (
          <div className="mt-6 flex flex-wrap items-center gap-3">
            <button
              onClick={handleRegister}
              disabled={registered}
              className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-60 text-sm font-medium"
            >
              {registered ? "Registered" : "Register for Challenge"}
            </button>
          </div>
        )}
        {message && <div className="mt-3 text-sm text-emerald-400">{message}</div>}
      </div>

      {user && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-4">
          <h2 className="font-semibold text-lg">Submit Solution</h2>
          {challenge.category === "coding" && (
            <textarea
              rows={8}
              value={code}
              onChange={(e) => setCode(e.target.value)}
              className="w-full font-mono text-sm p-3 rounded-lg bg-slate-950 border border-slate-700"
            />
          )}
          {challenge.category === "design" && (
            <input
              type="url"
              placeholder="https://figma.com/file/..."
              value={designUrl}
              onChange={(e) => setDesignUrl(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700"
            />
          )}
          <button
            onClick={handleSubmit}
            className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium"
          >
            Submit Attempt
          </button>
        </div>
      )}

      {submissions.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
          <h2 className="font-semibold text-lg mb-3">Submission History</h2>
          <div className="space-y-2">
            {submissions.map((s) => (
              <div key={s.id} className="flex items-center justify-between p-3 rounded-lg bg-slate-950 border border-slate-800 text-sm">
                <span>Attempt #{s.attempt_number}</span>
                <span className="capitalize text-slate-300">{s.status}</span>
                <span className="font-semibold text-indigo-300">
                  {s.score}/{s.max_score}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
