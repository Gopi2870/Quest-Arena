import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Brain, Lightbulb, MessageSquare, Route, Sparkles, Wand2 } from "lucide-react";
import { apiRequest } from "../api/client";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { useAuth } from "../context/AuthContext";

interface SkillGaps {
  weakest_category: string;
  strongest_category: string;
  categories: Record<string, { attempts: number; pass_rate_percent: number; mastery_score: number }>;
}

interface MentorMessage {
  id: number;
  role: string;
  content: string;
}

interface LearningPathItem {
  id: number;
  goal: string;
  target_category: string;
  steps: Array<{ step: number; title: string; difficulty: string }>;
}

export function AIStudioPage() {
  const { user } = useAuth();
  const [tab, setTab] = useState<"insights" | "mentor" | "paths" | "tools">("insights");
  const [gaps, setGaps] = useState<SkillGaps | null>(null);
  const [adaptive, setAdaptive] = useState<{ recommended_difficulty: string; rolling_pass_rate: number } | null>(null);
  const [mentorMsgs, setMentorMsgs] = useState<MentorMessage[]>([]);
  const [mentorInput, setMentorInput] = useState("");
  const [paths, setPaths] = useState<LearningPathItem[]>([]);
  const [goal, setGoal] = useState("Master Algorithms");
  const [codeInput, setCodeInput] = useState("def solve(n):\n    return n * 2\n");
  const [explanation, setExplanation] = useState("");
  const [reviewResult, setReviewResult] = useState<{
    quality_score: number;
    suggestions: string[];
  } | null>(null);
  const [usageAnalytics, setUsageAnalytics] = useState<{ total_requests: number } | null>(null);
  const [providerHealth, setProviderHealth] = useState<{ overall_status: string } | null>(null);
  const [quota, setQuota] = useState<{ remaining: number; daily_limit: number } | null>(null);
  const [draftTopic, setDraftTopic] = useState("Graph Algorithms");
  const [draftType, setDraftType] = useState<"coding" | "quiz" | "aptitude">("coding");
  const [drafts, setDrafts] = useState<Array<{ id: number; title: string; quality_score: number; status: string }>>([]);

  useEffect(() => {
    if (!user) return;
    void apiRequest<SkillGaps>("/ai/skill-gaps").then(setGaps).catch(() => {});
    void apiRequest<{ recommended_difficulty: string; rolling_pass_rate: number }>("/ai/adaptive-difficulty")
      .then(setAdaptive)
      .catch(() => {});
    void apiRequest<MentorMessage[]>("/ai/mentor/history").then(setMentorMsgs).catch(() => {});
    void apiRequest<LearningPathItem[]>("/ai/learning-paths").then(setPaths).catch(() => {});
    void apiRequest<{ total_requests: number }>("/ai/usage/analytics").then(setUsageAnalytics).catch(() => {});
    void apiRequest<{ overall_status: string }>("/ai/v2/providers/health").then(setProviderHealth).catch(() => {});
    void apiRequest<{ remaining: number; daily_limit: number }>("/ai/v3/quota/my").then(setQuota).catch(() => {});
    void apiRequest<Array<{ id: number; title: string; quality_score: number; status: string }>>("/ai/v2/drafts")
      .then(setDrafts)
      .catch(() => {});
  }, [user]);

  const sendMentor = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!mentorInput.trim()) return;
    await apiRequest<MentorMessage>("/ai/mentor/chat", {
      method: "POST",
      body: JSON.stringify({ message: mentorInput }),
    });
    setMentorInput("");
    const updated = await apiRequest<MentorMessage[]>("/ai/mentor/history");
    setMentorMsgs(updated);
  };

  const createPath = async (e: React.FormEvent) => {
    e.preventDefault();
    const lp = await apiRequest<LearningPathItem>("/ai/learning-paths", {
      method: "POST",
      body: JSON.stringify({ goal, target_category: gaps?.weakest_category || "coding" }),
    });
    setPaths((prev) => [lp, ...prev]);
  };

  const explain = async () => {
    const res = await apiRequest<{ summary: string }>("/ai/explain-code", {
      method: "POST",
      body: JSON.stringify({ code: codeInput, language: "python" }),
    });
    setExplanation(res.summary);
  };

  const runCodeReview = async () => {
    const res = await apiRequest<{ quality_score: number; suggestions: string[] }>("/ai/code-review", {
      method: "POST",
      body: JSON.stringify({ code: codeInput, language: "python" }),
    });
    setReviewResult(res);
  };

  const generateDraft = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!draftTopic.trim()) return;
    const created = await apiRequest<{ id: number; title: string; quality_score: number; status: string }>(
      "/ai/v2/drafts/generate",
      {
        method: "POST",
        body: JSON.stringify({ draft_type: draftType, topic: draftTopic, difficulty: "medium" }),
      }
    );
    setDrafts((prev) => [created, ...prev]);
  };

  const reviewDraft = async (id: number, decision: "approved" | "rejected") => {
    const updated = await apiRequest<{ id: number; status: string }>(`/ai/v2/drafts/${id}/review`, {
      method: "POST",
      body: JSON.stringify({ decision, review_notes: `Reviewed in AI Studio (${decision})` }),
    });
    setDrafts((prev) => prev.map((d) => (d.id === id ? { ...d, status: updated.status } : d)));
  };

  if (!user) {
    return (
      <Card>
        Please <Link to="/login" className="text-indigo-400 underline">sign in</Link> to unlock AI Coach & ML Insights.
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Sparkles className="w-6 h-6 text-indigo-400" /> AI Coach & ML Intelligence
        </h1>
        <p className="text-slate-400 text-sm">Skill-gap analytics, adaptive difficulty, learning paths, and AI mentor.</p>
      </div>

      <div className="flex flex-wrap gap-2">
        {(
          [
            ["insights", "Skill Gaps & ML", Brain],
            ["mentor", "AI Mentor Chat", MessageSquare],
            ["paths", "Learning Paths", Route],
            ["tools", "Code Explainer", Wand2],
          ] as const
        ).map(([id, label, Icon]) => (
          <Button key={id} variant={tab === id ? "primary" : "secondary"} size="sm" onClick={() => setTab(id)}>
            <Icon className="w-4 h-4" /> {label}
          </Button>
        ))}
      </div>

      {tab === "insights" && gaps && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card>
              <div className="text-xs text-slate-400">Strongest Arena</div>
              <div className="text-xl font-bold capitalize text-emerald-400 mt-1">{gaps.strongest_category}</div>
            </Card>
            <Card>
              <div className="text-xs text-slate-400">Focus Growth Area</div>
              <div className="text-xl font-bold capitalize text-amber-400 mt-1">{gaps.weakest_category}</div>
            </Card>
            <Card>
              <div className="text-xs text-slate-400">Adaptive Difficulty</div>
              <div className="text-xl font-bold capitalize text-indigo-300 mt-1">
                {adaptive?.recommended_difficulty || "medium"}
              </div>
            </Card>
          </div>
          <Card title="Category Mastery Breakdown">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {Object.entries(gaps.categories).map(([cat, st]) => (
                <div key={cat} className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex justify-between text-sm">
                  <span className="capitalize font-semibold">{cat}</span>
                  <span className="text-slate-400">
                    {st.attempts} attempts • <span className="text-indigo-300 font-bold">{st.mastery_score}% mastery</span>
                  </span>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}

      {tab === "mentor" && (
        <Card title="AI Mentor" subtitle="Context-aware coaching grounded in your verified submissions.">
          <div className="space-y-2 max-h-72 overflow-y-auto mb-4">
            {mentorMsgs.map((m) => (
              <div
                key={m.id}
                className={`p-3 rounded-xl text-sm ${
                  m.role === "user" ? "bg-indigo-600/20 border border-indigo-500/30 ml-8" : "bg-slate-950 border border-slate-800 mr-8"
                }`}
              >
                <div className="text-[10px] uppercase text-slate-400 mb-1">{m.role}</div>
                {m.content}
              </div>
            ))}
          </div>
          <form onSubmit={sendMentor} className="flex gap-2">
            <input
              type="text"
              value={mentorInput}
              onChange={(e) => setMentorInput(e.target.value)}
              placeholder="Ask your AI mentor what to practice next..."
              className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
            />
            <Button type="submit">Send</Button>
          </form>
        </Card>
      )}

      {tab === "paths" && (
        <div className="space-y-4">
          <Card title="Generate Personalized Learning Path">
            <form onSubmit={createPath} className="flex gap-2">
              <input
                type="text"
                value={goal}
                onChange={(e) => setGoal(e.target.value)}
                className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
              />
              <Button type="submit">
                <Lightbulb className="w-4 h-4" /> Build Roadmap
              </Button>
            </form>
          </Card>
          {paths.map((lp) => (
            <Card key={lp.id} title={lp.goal} actions={<Badge tone="indigo">{lp.target_category}</Badge>}>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-sm">
                {lp.steps.map((s) => (
                  <div key={s.step} className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                    Step {s.step}: {s.title} <Badge>{s.difficulty}</Badge>
                  </div>
                ))}
              </div>
            </Card>
          ))}
        </div>
      )}

      {tab === "tools" && (
        <div className="space-y-4">
          <Card
            title="AST + AI Code Explainer & Reviewer"
            actions={
              <div className="flex items-center gap-2">
                {providerHealth && <Badge tone="emerald">AI: {providerHealth.overall_status}</Badge>}
                {quota && <Badge tone="amber">Quota: {quota.remaining}/{quota.daily_limit}</Badge>}
                {usageAnalytics && <Badge tone="indigo">{usageAnalytics.total_requests} AI requests</Badge>}
              </div>
            }
          >
            <textarea
              rows={6}
              value={codeInput}
              onChange={(e) => setCodeInput(e.target.value)}
              className="w-full font-mono text-sm p-3 rounded-lg bg-slate-950 border border-slate-700 mb-3"
            />
            <div className="flex flex-wrap gap-2">
              <Button onClick={() => void explain()}>Explain Code</Button>
              <Button variant="secondary" onClick={() => void runCodeReview()}>Run Code Review</Button>
            </div>
            {explanation && (
              <div className="mt-4 p-3 rounded-lg bg-slate-950 border border-indigo-500/30 text-sm text-slate-200">
                {explanation}
              </div>
            )}
            {reviewResult && (
              <div className="mt-4 p-3 rounded-lg bg-slate-950 border border-emerald-500/30 text-sm text-slate-200 space-y-1">
                <div className="font-semibold text-emerald-300">Quality Score: {reviewResult.quality_score}/100</div>
                <ul className="list-disc pl-5 text-xs text-slate-300">
                  {reviewResult.suggestions.map((s, idx) => (
                    <li key={idx}>{s}</li>
                  ))}
                </ul>
              </div>
            )}
          </Card>

          <Card title="AI Challenge & Quiz Draft Generator">
            <form onSubmit={(e) => void generateDraft(e)} className="flex flex-wrap gap-2 mb-3">
              <select
                value={draftType}
                onChange={(e) => setDraftType(e.target.value as "coding" | "quiz" | "aptitude")}
                className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
              >
                <option value="coding">Coding</option>
                <option value="quiz">Quiz</option>
                <option value="aptitude">Aptitude</option>
              </select>
              <input
                value={draftTopic}
                onChange={(e) => setDraftTopic(e.target.value)}
                placeholder="Topic..."
                className="flex-1 min-w-[180px] px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
              />
              <Button type="submit">Generate Validated Draft</Button>
            </form>
            <div className="space-y-2">
              {drafts.map((d) => (
                <div key={d.id} className="flex items-center justify-between text-xs p-2.5 rounded-lg bg-slate-950 border border-slate-800">
                  <span className="font-medium text-slate-200">{d.title}</span>
                  <div className="flex items-center gap-2">
                    <Badge tone="indigo">Quality {d.quality_score}</Badge>
                    <Badge tone={d.status === "approved" ? "emerald" : "slate"}>{d.status}</Badge>
                    {d.status === "pending_review" && ["admin", "org_admin", "reviewer"].includes(user.role) && (
                      <>
                        <Button size="sm" onClick={() => void reviewDraft(d.id, "approved")}>
                          Approve
                        </Button>
                        <Button size="sm" variant="secondary" onClick={() => void reviewDraft(d.id, "rejected")}>
                          Reject
                        </Button>
                      </>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
