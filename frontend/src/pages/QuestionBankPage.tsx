import React, { useEffect, useState } from "react";
import { BookOpen, Plus } from "lucide-react";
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

export function QuestionBankPage() {
  const { user } = useAuth();
  const [items, setItems] = useState<QBItem[]>([]);
  const [topic, setTopic] = useState("");
  const [prompt, setPrompt] = useState("");
  const [optionsText, setOptionsText] = useState("Option A, Option B, Option C, Option D");
  const [correct, setCorrect] = useState("Option A");
  const [notice, setNotice] = useState("");

  const load = async () => {
    const data = await apiRequest<QBItem[]>("/question-bank");
    setItems(data);
  };

  useEffect(() => {
    void load().catch(() => {});
  }, []);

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
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <BookOpen className="w-6 h-6 text-indigo-400" /> Question Bank
        </h1>
        <p className="text-slate-400 text-sm">Reusable quiz and aptitude problems for organizers and tournaments.</p>
      </div>

      {notice && <Alert tone="success">{notice}</Alert>}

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
