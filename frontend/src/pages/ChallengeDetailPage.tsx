import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Bookmark, CheckCircle2, Clock, MessageSquare, Play, ThumbsUp, BookOpen } from "lucide-react";
import { apiRequest } from "../api/client";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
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

interface QuizQuestion {
  id: string;
  type: "single" | "multi" | "numeric";
  prompt: string;
  options?: string[];
  points?: number;
}

interface CommentItem {
  id: number;
  user_id: number;
  body: string;
  upvotes: number;
  created_at: string;
}

interface SolutionItem {
  id: number;
  title: string;
  language: string;
  code_or_notes: string;
  complexity_notes: string;
  upvotes: number;
}

export function ChallengeDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const [challenge, setChallenge] = useState<Challenge | null>(null);
  const [submissions, setSubmissions] = useState<Submission[]>([]);
  const [comments, setComments] = useState<CommentItem[]>([]);
  const [solutions, setSolutions] = useState<SolutionItem[]>([]);
  const [bookmarked, setBookmarked] = useState(false);
  const [commentBody, setCommentBody] = useState("");
  const [solTitle, setSolTitle] = useState("");
  const [solBody, setSolBody] = useState("");
  const [registered, setRegistered] = useState(false);
  const [message, setMessage] = useState("");

  const [language, setLanguage] = useState("python");
  const [code, setCode] = useState("print(input())\n");
  const [stdin, setStdin] = useState("");
  const [runOutput, setRunOutput] = useState<{ stdout: string; stderr: string; runtime_ms: number } | null>(null);
  const [answers, setAnswers] = useState<Record<string, string | string[]>>({});
  const [secondsLeft, setSecondsLeft] = useState<number | null>(null);
  const [designUrl, setDesignUrl] = useState("");
  const [designNotes, setDesignNotes] = useState("");
  const [reviewSubmissionId, setReviewSubmissionId] = useState<number | null>(null);
  const [rubricUsability, setRubricUsability] = useState(8);
  const [rubricVisuals, setRubricVisuals] = useState(8);
  const [reviewComments, setReviewComments] = useState("");

  useEffect(() => {
    if (!id) return;
    void apiRequest<Challenge>(`/challenges/${id}`)
      .then((ch) => {
        setChallenge(ch);
        if (ch.category === "quiz" || ch.category === "aptitude") {
          setSecondsLeft(ch.time_limit_minutes * 60);
        }
      })
      .catch(() => {});
    void apiRequest<CommentItem[]>(`/challenges/${id}/comments`).then(setComments).catch(() => {});
    void apiRequest<SolutionItem[]>(`/solutions/challenge/${id}`).then(setSolutions).catch(() => {});
    if (user) {
      void apiRequest<Submission[]>(`/challenges/${id}/submissions`).then(setSubmissions).catch(() => {});
    }
  }, [id, user]);

  useEffect(() => {
    if (secondsLeft === null || secondsLeft <= 0) return;
    const timer = setInterval(() => setSecondsLeft((s) => (s && s > 0 ? s - 1 : 0)), 1000);
    return () => clearInterval(timer);
  }, [secondsLeft]);

  const handleRegister = async () => {
    if (!id) return;
    await apiRequest(`/challenges/${id}/register`, { method: "POST" });
    setRegistered(true);
    setMessage("Enrolled in challenge!");
  };

  const handleBookmark = async () => {
    if (!id) return;
    const res = await apiRequest<{ bookmarked: boolean }>(`/challenges/${id}/bookmark`, { method: "POST" });
    setBookmarked(res.bookmarked);
  };

  const handleAddComment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!id || !commentBody.trim()) return;
    const c = await apiRequest<CommentItem>(`/challenges/${id}/comments`, {
      method: "POST",
      body: JSON.stringify({ body: commentBody }),
    });
    setComments((prev) => [c, ...prev]);
    setCommentBody("");
  };

  const handleUpvoteComment = async (cid: number) => {
    const updated = await apiRequest<CommentItem>(`/challenges/comments/${cid}/upvote`, { method: "POST" });
    setComments((prev) => prev.map((c) => (c.id === cid ? updated : c)));
  };

  const handlePublishSolution = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!id) return;
    const sol = await apiRequest<SolutionItem>(`/solutions/challenge/${id}`, {
      method: "POST",
      body: JSON.stringify({ title: solTitle, language, code_or_notes: solBody }),
    });
    setSolutions((prev) => [sol, ...prev]);
    setSolTitle("");
    setSolBody("");
  };

  const handleDryRun = async () => {
    const res = await apiRequest<{ stdout: string; stderr: string; runtime_ms: number }>("/assessments/coding/run", {
      method: "POST",
      body: JSON.stringify({ language, code, stdin }),
    });
    setRunOutput(res);
  };

  const handleSubmit = async () => {
    if (!id || !challenge) return;
    const payload =
      challenge.category === "coding"
        ? { language, code, stdin }
        : challenge.category === "design"
          ? { design_url: designUrl, notes: designNotes }
          : { answers };

    const sub = await apiRequest<Submission>(`/challenges/${id}/submissions`, {
      method: "POST",
      body: JSON.stringify({ payload }),
    });
    setSubmissions((prev) => [sub, ...prev]);
    setMessage(`Attempt #${sub.attempt_number}: ${sub.status} (${sub.score}/${sub.max_score})`);
  };

  const handleDesignReview = async () => {
    if (!reviewSubmissionId) return;
    await apiRequest(`/assessments/design/${reviewSubmissionId}/reviews`, {
      method: "POST",
      body: JSON.stringify({
        rubric_scores: { usability: rubricUsability, visuals: rubricVisuals },
        comments: reviewComments,
      }),
    });
    setMessage("Design review submitted!");
    if (id) {
      const updated = await apiRequest<Submission[]>(`/challenges/${id}/submissions`);
      setSubmissions(updated);
    }
  };

  if (!challenge) {
    return <div className="text-slate-400">Loading challenge...</div>;
  }

  const questions = (challenge.config?.questions as QuizQuestion[] | undefined) ?? [];

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
        <div className="flex items-center justify-between gap-4 mb-3">
          <span className="text-xs uppercase tracking-wider px-2.5 py-1 rounded-full bg-indigo-500/20 text-indigo-300">
            {challenge.category} • {challenge.difficulty}
          </span>
          <div className="flex items-center gap-4">
            {secondsLeft !== null && (
              <span className="flex items-center gap-1 text-sm text-sky-300 font-mono">
                <Clock className="w-4 h-4" />
                {Math.floor(secondsLeft / 60)}:{String(secondsLeft % 60).padStart(2, "0")}
              </span>
            )}
            <span className="text-sm text-amber-400 font-semibold">{challenge.xp_reward} XP</span>
          </div>
        </div>
        <h1 className="text-2xl font-bold mb-2">{challenge.title}</h1>
        <p className="text-slate-300 whitespace-pre-line">{challenge.description}</p>

        {user && (
          <div className="mt-5 flex flex-wrap items-center gap-3">
            <button
              onClick={handleRegister}
              disabled={registered}
              className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-60 text-sm font-medium"
            >
              {registered ? "Registered" : "Register for Challenge"}
            </button>
            <Button size="sm" variant="secondary" onClick={() => void handleBookmark()}>
              <Bookmark className="w-4 h-4" /> {bookmarked ? "Bookmarked" : "Bookmark"}
            </Button>
          </div>
        )}
        {message && <div className="mt-3 text-sm text-emerald-400">{message}</div>}
      </div>

      {user && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-4">
          <h2 className="font-semibold text-lg">Assessment Workspace</h2>

          {challenge.category === "coding" && (
            <>
              <div className="flex items-center gap-3">
                <select
                  value={language}
                  onChange={(e) => setLanguage(e.target.value)}
                  className="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-sm"
                >
                  <option value="python">Python</option>
                  <option value="javascript">JavaScript</option>
                </select>
                <button
                  onClick={handleDryRun}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-sm"
                >
                  <Play className="w-3.5 h-3.5" /> Run Code
                </button>
              </div>
              <textarea
                rows={8}
                value={code}
                onChange={(e) => setCode(e.target.value)}
                className="w-full font-mono text-sm p-3 rounded-lg bg-slate-950 border border-slate-700"
              />
              <input
                type="text"
                placeholder="Custom stdin (optional)"
                value={stdin}
                onChange={(e) => setStdin(e.target.value)}
                className="w-full font-mono text-sm px-3 py-2 rounded-lg bg-slate-950 border border-slate-700"
              />
              {runOutput && (
                <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 font-mono text-xs space-y-1">
                  <div className="text-slate-400">Runtime: {runOutput.runtime_ms}ms</div>
                  {runOutput.stdout && <div className="text-emerald-300">stdout: {runOutput.stdout}</div>}
                  {runOutput.stderr && <div className="text-rose-400">stderr: {runOutput.stderr}</div>}
                </div>
              )}
            </>
          )}

          {(challenge.category === "quiz" || challenge.category === "aptitude") && (
            <div className="space-y-4">
              {questions.length === 0 ? (
                <p className="text-sm text-slate-400">No structured questions configured for this challenge.</p>
              ) : (
                questions.map((q, idx) => (
                  <div key={q.id} className="p-4 rounded-xl bg-slate-950 border border-slate-800 space-y-2">
                    <div className="font-medium text-sm">
                      {idx + 1}. {q.prompt}
                    </div>
                    {q.type === "numeric" ? (
                      <input
                        type="text"
                        placeholder="Enter numeric answer"
                        value={(answers[q.id] as string) || ""}
                        onChange={(e) => setAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))}
                        className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-sm"
                      />
                    ) : (
                      <div className="space-y-1.5">
                        {(q.options || []).map((opt) => (
                          <label key={opt} className="flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
                            <input
                              type={q.type === "multi" ? "checkbox" : "radio"}
                              name={q.id}
                              checked={
                                q.type === "multi"
                                  ? ((answers[q.id] as string[]) || []).includes(opt)
                                  : answers[q.id] === opt
                              }
                              onChange={() => {
                                if (q.type === "multi") {
                                  const curr = (answers[q.id] as string[]) || [];
                                  const next = curr.includes(opt) ? curr.filter((x) => x !== opt) : [...curr, opt];
                                  setAnswers((prev) => ({ ...prev, [q.id]: next }));
                                } else {
                                  setAnswers((prev) => ({ ...prev, [q.id]: opt }));
                                }
                              }}
                            />
                            {opt}
                          </label>
                        ))}
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          )}

          {challenge.category === "design" && (
            <div className="space-y-3">
              <input
                type="url"
                placeholder="Design link (Figma, Dribbble, Behance...)"
                value={designUrl}
                onChange={(e) => setDesignUrl(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
              />
              <textarea
                rows={3}
                placeholder="Design rationale & notes..."
                value={designNotes}
                onChange={(e) => setDesignNotes(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
              />
            </div>
          )}

          <button
            onClick={handleSubmit}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium"
          >
            <CheckCircle2 className="w-4 h-4" /> Submit Attempt
          </button>
        </div>
      )}

      {submissions.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-3">
          <h2 className="font-semibold text-lg">Submission History</h2>
          {submissions.map((s) => (
            <div key={s.id} className="flex flex-wrap items-center justify-between gap-2 p-3 rounded-lg bg-slate-950 border border-slate-800 text-sm">
              <span>Attempt #{s.attempt_number}</span>
              <span className="capitalize text-slate-300">{s.status}</span>
              <span className={`font-semibold ${s.passed ? "text-emerald-400" : "text-indigo-300"}`}>
                {s.score}/{s.max_score} {s.passed ? "✓ Passed" : ""}
              </span>
              {challenge.category === "design" && (
                <button
                  onClick={() => setReviewSubmissionId(s.id)}
                  className="text-xs px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700"
                >
                  Review
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {reviewSubmissionId && (
        <div className="bg-slate-900 border border-indigo-500/40 rounded-2xl p-6 space-y-3">
          <h3 className="font-semibold">Rubric Review for Submission #{reviewSubmissionId}</h3>
          <div className="grid grid-cols-2 gap-4 text-sm">
            <label>
              Usability (1-10):
              <input
                type="number"
                min={1}
                max={10}
                value={rubricUsability}
                onChange={(e) => setRubricUsability(Number(e.target.value))}
                className="w-full mt-1 px-3 py-1.5 rounded bg-slate-950 border border-slate-700"
              />
            </label>
            <label>
              Visuals (1-10):
              <input
                type="number"
                min={1}
                max={10}
                value={rubricVisuals}
                onChange={(e) => setRubricVisuals(Number(e.target.value))}
                className="w-full mt-1 px-3 py-1.5 rounded bg-slate-950 border border-slate-700"
              />
            </label>
          </div>
          <textarea
            rows={2}
            placeholder="Reviewer comments..."
            value={reviewComments}
            onChange={(e) => setReviewComments(e.target.value)}
            className="w-full px-3 py-2 rounded bg-slate-950 border border-slate-700 text-sm"
          />
          <button
            onClick={handleDesignReview}
            className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium"
          >
            Submit Rubric Review
          </button>
        </div>
      )}

      <Card title="Discussion" actions={<MessageSquare className="w-4 h-4 text-indigo-400" />}>
        {user && (
          <form onSubmit={handleAddComment} className="flex gap-2 mb-4">
            <input
              type="text"
              placeholder="Ask a question or share a tip..."
              value={commentBody}
              onChange={(e) => setCommentBody(e.target.value)}
              className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
            />
            <Button type="submit" size="sm">Post</Button>
          </form>
        )}
        <div className="space-y-2 text-sm">
          {comments.map((c) => (
            <div key={c.id} className="flex items-center justify-between p-3 rounded-lg bg-slate-950 border border-slate-800">
              <span className="text-slate-200">{c.body}</span>
              <Button size="sm" variant="ghost" onClick={() => void handleUpvoteComment(c.id)}>
                <ThumbsUp className="w-3.5 h-3.5" /> {c.upvotes}
              </Button>
            </div>
          ))}
        </div>
      </Card>

      <Card title="Editorial Solutions" actions={<BookOpen className="w-4 h-4 text-emerald-400" />}>
        {user && (
          <form onSubmit={handlePublishSolution} className="space-y-2 mb-4">
            <input
              type="text"
              placeholder="Solution title (available after passing)"
              value={solTitle}
              onChange={(e) => setSolTitle(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
            />
            <textarea
              rows={3}
              placeholder="Explain your approach or paste solution code..."
              value={solBody}
              onChange={(e) => setSolBody(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm font-mono"
            />
            <Button type="submit" size="sm" variant="secondary">Publish Solution</Button>
          </form>
        )}
        <div className="space-y-2 text-sm">
          {solutions.map((s) => (
            <div key={s.id} className="p-3 rounded-lg bg-slate-950 border border-slate-800 space-y-1">
              <div className="font-semibold">{s.title} ({s.language})</div>
              <pre className="text-xs font-mono text-slate-300 overflow-x-auto">{s.code_or_notes}</pre>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
