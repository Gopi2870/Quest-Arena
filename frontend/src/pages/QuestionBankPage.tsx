import React, { useEffect, useState } from "react";
import { BookOpen, Brain, Plus, Shuffle } from "lucide-react";
import { apiRequest } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { useAuth } from "../context/AuthContext";

interface QBItem {
  id: number;
  category: string;
  difficulty: string;
  topic: string;
  prompt: string;
  options: string[];
  usage_count: number;
}

interface AptitudeDomain {
  id: string;
  name: string;
  description: string;
}

interface PracticeQuestion {
  id: string;
  prompt: string;
  options: string[];
}

interface PracticeResult {
  score: number;
  accuracy_percent: number;
  avg_seconds_per_question: number;
  recommended_next_difficulty: string;
  xp_earned: number;
}

export function QuestionBankPage() {
  const { user, refreshUser } = useAuth();
  const [items, setItems] = useState<QBItem[]>([]);
  const [qbStats, setQbStats] = useState<{ total: number; by_difficulty: Record<string, number> } | null>(null);
  const [difficultyFilter, setDifficultyFilter] = useState("");
  const [domains, setDomains] = useState<AptitudeDomain[]>([]);
  const [selectedDomain, setSelectedDomain] = useState("numerical");
  const [sessionId, setSessionId] = useState<number | null>(null);
  const [practiceQuestions, setPracticeQuestions] = useState<PracticeQuestion[]>([]);
  const [practiceAnswers, setPracticeAnswers] = useState<Record<string, string>>({});
  const [practiceResult, setPracticeResult] = useState<PracticeResult | null>(null);
  const [topic, setTopic] = useState("");
  const [prompt, setPrompt] = useState("");
  const [optionsText, setOptionsText] = useState("Option A, Option B, Option C, Option D");
  const [correct, setCorrect] = useState("Option A");
  const [notice, setNotice] = useState("");

  const load = async (diff = difficultyFilter) => {
    const qs = diff ? `?difficulty=${encodeURIComponent(diff)}` : "";
    const [data, doms, stats] = await Promise.all([
      apiRequest<QBItem[]>(`/question-bank${qs}`),
      apiRequest<AptitudeDomain[]>("/aptitude/domains"),
      apiRequest<{ total: number; by_difficulty: Record<string, number> }>("/question-bank/stats").catch(() => null),
    ]);
    setItems(data);
    setDomains(doms);
    if (stats) setQbStats(stats);
  };

  useEffect(() => {
    void load().catch(() => {});
  }, []);

  const handleRandomSet = async () => {
    const qs = difficultyFilter ? `&difficulty=${encodeURIComponent(difficultyFilter)}` : "";
    const randomItems = await apiRequest<QBItem[]>(`/question-bank/random-set?count=5${qs}`);
    setItems(randomItems);
    setNotice(`Loaded ${randomItems.length} randomized practice question(s).`);
  };

  const handleStartPractice = async () => {
    setPracticeResult(null);
    const res = await apiRequest<{ session_id: number; questions: PracticeQuestion[] }>("/aptitude/practice/start", {
      method: "POST",
      body: JSON.stringify({ domain: selectedDomain, difficulty: "medium", question_count: 3 }),
    });
    setSessionId(res.session_id);
    setPracticeQuestions(res.questions);
    setPracticeAnswers({});
  };

  const handleSubmitPractice = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!sessionId) return;
    const res = await apiRequest<PracticeResult>(`/aptitude/practice/${sessionId}/submit`, {
      method: "POST",
      body: JSON.stringify({ answers: practiceAnswers, duration_seconds: 45 }),
    });
    setPracticeResult(res);
    setSessionId(null);
    setPracticeQuestions([]);
    await refreshUser();
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    const options = optionsText.split(",").map((s) => s.trim()).filter(Boolean);
    await apiRequest<QBItem>("/question-bank", {
      method: "POST",
      body: JSON.stringify({
        category: "quiz",
        difficulty: "medium",
        topic,
        prompt,
        options,
        correct_answer: correct,
      }),
    });
    setTopic("");
    setPrompt("");
    setNotice("Question added to shared Question Bank!");
    await load();
  };

  return (
    <div className="space-y-6 max-w-5xl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <BookOpen className="w-6 h-6 text-indigo-400" /> Question Bank
          </h1>
          <p className="text-slate-400 text-sm">Reusable quiz and aptitude problems for organizers and tournaments.</p>
        </div>
        <div className="flex items-center gap-2">
          {qbStats && <Badge tone="indigo">{qbStats.total} total</Badge>}
          <select
            value={difficultyFilter}
            onChange={(e) => {
              setDifficultyFilter(e.target.value);
              void load(e.target.value);
            }}
            className="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-xs"
          >
            <option value="">All Difficulties</option>
            <option value="easy">Easy</option>
            <option value="medium">Medium</option>
            <option value="hard">Hard</option>
          </select>
          <Button variant="secondary" size="sm" onClick={() => void handleRandomSet()}>
            <Shuffle className="w-3.5 h-3.5" /> Random Set
          </Button>
        </div>
      </div>

      {notice && <Alert tone="success">{notice}</Alert>}

      {user && (
        <Card title="Adaptive Aptitude Practice" subtitle="Train numerical, logical, verbal, analytical, and data interpretation reasoning.">
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-3">
              <select
                value={selectedDomain}
                onChange={(e) => setSelectedDomain(e.target.value)}
                className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
              >
                {domains.length > 0 ? (
                  domains.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.name}
                    </option>
                  ))
                ) : (
                  <option value="numerical">Numerical Reasoning</option>
                )}
              </select>
              <Button size="sm" onClick={() => void handleStartPractice()}>
                <Brain className="w-4 h-4" /> Start Practice Sprint
              </Button>
            </div>

            {practiceQuestions.length > 0 && (
              <form onSubmit={handleSubmitPractice} className="space-y-3">
                {practiceQuestions.map((q, idx) => (
                  <div key={q.id} className="p-3 rounded-lg bg-slate-950 border border-slate-800 space-y-2 text-sm">
                    <div className="font-medium">
                      {idx + 1}. {q.prompt}
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {q.options.map((opt) => (
                        <button
                          key={opt}
                          type="button"
                          onClick={() => setPracticeAnswers((prev) => ({ ...prev, [q.id]: opt }))}
                          className={`px-3 py-1 rounded border text-xs ${
                            practiceAnswers[q.id] === opt
                              ? "bg-indigo-600 border-indigo-400 text-white"
                              : "bg-slate-900 border-slate-700 text-slate-300"
                          }`}
                        >
                          {opt}
                        </button>
                      ))}
                    </div>
                  </div>
                ))}
                <Button type="submit" size="sm">Submit Aptitude Sprint</Button>
              </form>
            )}

            {practiceResult && (
              <Alert tone="success">
                Score: {practiceResult.score}% • Accuracy: {practiceResult.accuracy_percent}% • +{practiceResult.xp_earned} XP • Next Difficulty:{" "}
                <strong>{practiceResult.recommended_next_difficulty}</strong>
              </Alert>
            )}
          </div>
        </Card>
      )}

      {user && (
        <Card title="Contribute Question">
          <form onSubmit={handleCreate} className="space-y-3">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <input
                type="text"
                required
                placeholder="Topic (e.g. Distributed Systems)"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
              />
              <input
                type="text"
                required
                placeholder="Correct answer"
                value={correct}
                onChange={(e) => setCorrect(e.target.value)}
                className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
              />
            </div>
            <input
              type="text"
              required
              placeholder="Question prompt..."
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
            />
            <input
              type="text"
              placeholder="Comma-separated options"
              value={optionsText}
              onChange={(e) => setOptionsText(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
            />
            <Button type="submit">
              <Plus className="w-4 h-4" /> Save Question
            </Button>
          </form>
        </Card>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {items.map((item) => (
          <Card key={item.id}>
            <div className="flex items-center justify-between mb-2">
              <Badge tone="indigo">{item.topic}</Badge>
              <span className="text-xs text-slate-400">Used {item.usage_count}x</span>
            </div>
            <div className="font-semibold text-sm">{item.prompt}</div>
            <div className="text-xs text-slate-400 mt-2">{item.options.join(" • ")}</div>
          </Card>
        ))}
      </div>
    </div>
  );
}
