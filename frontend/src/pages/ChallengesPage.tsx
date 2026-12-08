import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Plus, Search, Clock, Zap } from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";

export interface Challenge {
  id: number;
  title: string;
  slug: string;
  description: string;
  category: "coding" | "quiz" | "aptitude" | "design";
  difficulty: "easy" | "medium" | "hard" | "expert";
  status: "draft" | "published" | "archived";
  xp_reward: number;
  time_limit_minutes: number;
  max_attempts: number;
  config: Record<string, unknown>;
  creator_id: number;
}

const categoryColors: Record<string, string> = {
  coding: "bg-sky-500/15 text-sky-300 border-sky-500/30",
  quiz: "bg-purple-500/15 text-purple-300 border-purple-500/30",
  aptitude: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  design: "bg-pink-500/15 text-pink-300 border-pink-500/30",
};

export function ChallengesPage() {
  const { user } = useAuth();
  const [challenges, setChallenges] = useState<Challenge[]>([]);
  const [category, setCategory] = useState("");
  const [search, setSearch] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [newCategory, setNewCategory] = useState<"coding" | "quiz" | "aptitude" | "design">("coding");
  const [difficulty, setDifficulty] = useState<"easy" | "medium" | "hard" | "expert">("medium");
  const [xpReward, setXpReward] = useState(100);
  const [error, setError] = useState("");

  const loadChallenges = async () => {
    const params = new URLSearchParams();
    if (category) params.set("category", category);
    if (search.trim()) params.set("search", search.trim());
    const qs = params.toString();
    const data = await apiRequest<Challenge[]>(`/challenges${qs ? `?${qs}` : ""}`);
    setChallenges(data);
  };

  useEffect(() => {
    void loadChallenges().catch(() => setChallenges([]));
  }, [category]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiRequest<Challenge>("/challenges", {
        method: "POST",
        body: JSON.stringify({
          title,
          description,
          category: newCategory,
          difficulty,
          xp_reward: Number(xpReward),
        }),
      });
      setTitle("");
      setDescription("");
      setShowCreate(false);
      await loadChallenges();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create challenge");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Challenge Arena</h1>
          <p className="text-slate-400 text-sm">Compete across Coding, Quiz, Aptitude, and Design quests.</p>
        </div>
        {user && (
          <button
            onClick={() => setShowCreate(!showCreate)}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium"
          >
            <Plus className="w-4 h-4" />
            New Challenge
          </button>
        )}
      </div>

      {showCreate && (
        <form onSubmit={handleCreate} className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-4">
          <h2 className="font-semibold text-lg">Create Challenge</h2>
          {error && <div className="text-sm text-rose-400">{error}</div>}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <input
              type="text"
              required
              minLength={3}
              placeholder="Challenge title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700"
            />
            <select
              value={newCategory}
              onChange={(e) => setNewCategory(e.target.value as Challenge["category"])}
              className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700"
            >
              <option value="coding">Coding</option>
              <option value="quiz">Quiz</option>
              <option value="aptitude">Aptitude</option>
              <option value="design">Design</option>
            </select>
            <div className="flex gap-2">
              <select
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value as Challenge["difficulty"])}
                className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700"
              >
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
                <option value="expert">Expert</option>
              </select>
              <input
                type="number"
                min={10}
                max={5000}
                value={xpReward}
                onChange={(e) => setXpReward(Number(e.target.value))}
                className="w-24 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700"
                title="XP Reward"
              />
            </div>
          </div>
          <textarea
            required
            minLength={10}
            rows={3}
            placeholder="Describe the challenge prompt and evaluation criteria..."
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700"
          />
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setShowCreate(false)} className="px-4 py-2 rounded-lg bg-slate-800 text-sm">
              Cancel
            </button>
            <button type="submit" className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium">
              Publish Challenge
            </button>
          </div>
        </form>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
          <input
            type="text"
            placeholder="Search challenges..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && void loadChallenges()}
            className="w-full pl-9 pr-3 py-2 rounded-lg bg-slate-900 border border-slate-800 text-sm"
          />
        </div>
        {["", "coding", "quiz", "aptitude", "design"].map((cat) => (
          <button
            key={cat || "all"}
            onClick={() => setCategory(cat)}
            className={`px-3 py-2 rounded-lg text-sm font-medium capitalize border ${
              category === cat
                ? "bg-indigo-600 text-white border-indigo-500"
                : "bg-slate-900 text-slate-300 border-slate-800 hover:bg-slate-800"
            }`}
          >
            {cat || "All"}
          </button>
        ))}
      </div>

      {challenges.length === 0 ? (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-10 text-center text-slate-400">
          No challenges found. Create one to launch the arena!
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {challenges.map((ch) => (
            <Link
              key={ch.id}
              to={`/challenges/${ch.id}`}
              className="bg-slate-900 border border-slate-800 hover:border-indigo-500/50 rounded-xl p-5 flex flex-col justify-between transition"
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-3">
                  <span className={`text-xs px-2.5 py-1 rounded-full border capitalize ${categoryColors[ch.category]}`}>
                    {ch.category}
                  </span>
                  <span className="text-xs text-slate-400 capitalize">{ch.difficulty}</span>
                </div>
                <h3 className="font-semibold text-lg mb-2">{ch.title}</h3>
                <p className="text-sm text-slate-400 line-clamp-2">{ch.description}</p>
              </div>
              <div className="mt-4 pt-3 border-t border-slate-800 flex items-center justify-between text-xs text-slate-400">
                <span className="flex items-center gap-1 text-amber-400 font-medium">
                  <Zap className="w-3.5 h-3.5" /> {ch.xp_reward} XP
                </span>
                <span className="flex items-center gap-1">
                  <Clock className="w-3.5 h-3.5" /> {ch.time_limit_minutes}m
                </span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
