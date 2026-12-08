import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Sparkles, Lightbulb, Wand2 } from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";

interface Recommendation {
  challenge_id: number;
  title: string;
  category: string;
  difficulty: string;
  xp_reward: number;
  match_score: number;
  reason: string;
}

export function AIStudioPage() {
  const { user } = useAuth();
  const [recs, setRecs] = useState<Recommendation[]>([]);
  const [category, setCategory] = useState("coding");
  const [prompt, setPrompt] = useState("");
  const [submissionText, setSubmissionText] = useState("");
  const [feedback, setFeedback] = useState<{ feedback: string; suggestions: string[] } | null>(null);

  const [topic, setTopic] = useState("Dynamic Programming");
  const [count, setCount] = useState(3);
  const [generatedQuiz, setGeneratedQuiz] = useState<Array<{ id: string; prompt: string; options: string[] }>>([]);

  useEffect(() => {
    if (user) {
      void apiRequest<{ recommendations: Recommendation[] }>("/ai/recommendations")
        .then((res) => setRecs(res.recommendations))
        .catch(() => {});
    }
  }, [user]);

  const handleFeedback = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiRequest<{ feedback: string; suggestions: string[] }>("/ai/feedback", {
      method: "POST",
      body: JSON.stringify({ category, challenge_prompt: prompt, submission_text: submissionText }),
    });
    setFeedback(res);
  };

  const handleGenerateQuiz = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiRequest<{ questions: Array<{ id: string; prompt: string; options: string[] }> }>(
      "/ai/generate-quiz",
      {
        method: "POST",
        body: JSON.stringify({ topic, difficulty: "medium", count: Number(count) }),
      }
    );
    setGeneratedQuiz(res.questions);
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Sparkles className="w-6 h-6 text-indigo-400" /> AI Intelligence Studio
        </h1>
        <p className="text-slate-400 text-sm">Personalized challenge recommendations, AI coaching, and quiz generation.</p>
      </div>

      {!user ? (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 text-slate-300">
          Please <Link to="/login" className="text-indigo-400 underline">sign in</Link> to unlock AI Studio.
        </div>
      ) : (
        <>
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-3">
            <h2 className="font-semibold text-lg flex items-center gap-2">
              <Lightbulb className="w-5 h-5 text-amber-400" /> Recommended Challenges for You
            </h2>
            {recs.length === 0 ? (
              <p className="text-sm text-slate-400">No new recommendations available right now.</p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {recs.map((r) => (
                  <Link
                    key={r.challenge_id}
                    to={`/challenges/${r.challenge_id}`}
                    className="p-4 rounded-xl bg-slate-950 border border-slate-800 hover:border-indigo-500/40"
                  >
                    <div className="flex justify-between text-xs text-indigo-300 mb-1">
                      <span className="capitalize">{r.category} • {r.difficulty}</span>
                      <span>{r.match_score}% match</span>
                    </div>
                    <div className="font-semibold">{r.title}</div>
                    <div className="text-xs text-slate-400 mt-1">{r.reason}</div>
                  </Link>
                ))}
              </div>
            )}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <form onSubmit={handleFeedback} className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-3">
              <h2 className="font-semibold text-lg">AI Coach & Feedback</h2>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
              >
                <option value="coding">Coding</option>
                <option value="design">Design</option>
                <option value="quiz">Quiz / Aptitude</option>
              </select>
              <input
                type="text"
                required
                placeholder="Challenge prompt or problem summary"
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
              />
              <textarea
                rows={4}
                required
                placeholder="Paste your code, design notes, or reasoning..."
                value={submissionText}
                onChange={(e) => setSubmissionText(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm font-mono"
              />
              <button type="submit" className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium">
                Analyze & Get Feedback
              </button>
              {feedback && (
                <div className="p-3 rounded-lg bg-slate-950 border border-indigo-500/30 text-sm space-y-2">
                  <div className="text-slate-200">{feedback.feedback}</div>
                  <ul className="list-disc pl-5 text-xs text-slate-400 space-y-1">
                    {feedback.suggestions.map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>
              )}
            </form>

            <form onSubmit={handleGenerateQuiz} className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-3">
              <h2 className="font-semibold text-lg flex items-center gap-2">
                <Wand2 className="w-4 h-4 text-purple-400" /> AI Quiz Generator
              </h2>
              <div className="flex gap-2">
                <input
                  type="text"
                  required
                  value={topic}
                  onChange={(e) => setTopic(e.target.value)}
                  className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
                />
                <input
                  type="number"
                  min={1}
                  max={10}
                  value={count}
                  onChange={(e) => setCount(Number(e.target.value))}
                  className="w-20 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
                />
              </div>
              <button type="submit" className="px-4 py-2 rounded-lg bg-purple-600 hover:bg-purple-500 text-sm font-medium">
                Generate Questions
              </button>
              {generatedQuiz.length > 0 && (
                <div className="space-y-2 text-xs">
                  {generatedQuiz.map((q) => (
                    <div key={q.id} className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                      <div className="font-semibold text-slate-200">{q.prompt}</div>
                      <div className="text-slate-400 mt-1">{q.options.join(" • ")}</div>
                    </div>
                  ))}
                </div>
              )}
            </form>
          </div>
        </>
      )}
    </div>
  );
}
