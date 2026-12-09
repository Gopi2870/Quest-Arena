import React, { useEffect, useState } from "react";
import { Code2, GitFork, Play, Save } from "lucide-react";
import { apiRequest } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { useAuth } from "../context/AuthContext";

interface Snippet {
  id: number;
  title: string;
  language: string;
  code: string;
  forks_count: number;
}

export function PlaygroundPage() {
  const { user } = useAuth();
  const [snippets, setSnippets] = useState<Snippet[]>([]);
  const [title, setTitle] = useState("Quick Python Test");
  const [code, setCode] = useState("print('Hello QuestArena!')\n");
  const [stdin, setStdin] = useState("");
  const [output, setOutput] = useState<{ stdout: string; stderr: string; runtime_ms: number } | null>(null);
  const [quality, setQuality] = useState<{ quality_score: number; functions: number } | null>(null);
  const [notice, setNotice] = useState("");

  const load = async () => {
    const data = await apiRequest<Snippet[]>("/snippets");
    setSnippets(data);
  };

  useEffect(() => {
    void load().catch(() => {});
  }, []);

  const handleRun = async () => {
    const res = await apiRequest<{ stdout: string; stderr: string; runtime_ms: number }>("/assessments/coding/run", {
      method: "POST",
      body: JSON.stringify({ language: "python", code, stdin }),
    });
    setOutput(res);
    const q = await apiRequest<{ quality_score: number; functions: number }>("/challenges/code-quality", {
      method: "POST",
      body: JSON.stringify({ code }),
    });
    setQuality(q);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/snippets", {
      method: "POST",
      body: JSON.stringify({ title, language: "python", code, is_public: true }),
    });
    setNotice("Snippet saved to Playground!");
    await load();
  };

  const handleFork = async (id: number) => {
    await apiRequest(`/snippets/${id}/fork`, { method: "POST" });
    setNotice("Snippet forked!");
    await load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Code2 className="w-6 h-6 text-indigo-400" /> Code Playground
        </h1>
        <p className="text-slate-400 text-sm">Experiment in the isolated sandbox, check AST quality, and fork snippets.</p>
      </div>

      {notice && <Alert tone="success">{notice}</Alert>}

      <Card title="Sandbox Editor">
        <form onSubmit={handleSave} className="space-y-3">
          <div className="flex flex-wrap gap-2">
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="flex-1 min-w-[200px] px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
            />
            {user && (
              <>
                <Button type="button" variant="secondary" onClick={() => void handleRun()}>
                  <Play className="w-4 h-4" /> Run & Analyze
                </Button>
                <Button type="submit">
                  <Save className="w-4 h-4" /> Save Snippet
                </Button>
              </>
            )}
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
        </form>

        {output && (
          <div className="mt-4 p-3 rounded-lg bg-slate-950 border border-slate-800 font-mono text-xs space-y-1">
            <div className="text-slate-400">
              Runtime: {output.runtime_ms}ms {quality && `• AST Quality: ${quality.quality_score}/100`}
            </div>
            {output.stdout && <div className="text-emerald-300">stdout: {output.stdout}</div>}
            {output.stderr && <div className="text-rose-400">stderr: {output.stderr}</div>}
          </div>
        )}
      </Card>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {snippets.map((s) => (
          <Card key={s.id}>
            <div className="flex items-center justify-between mb-2">
              <span className="font-semibold">{s.title}</span>
              <Badge tone="indigo">{s.language}</Badge>
            </div>
            <pre className="text-xs font-mono bg-slate-950 p-3 rounded-lg border border-slate-800 overflow-x-auto">
              {s.code.slice(0, 160)}
            </pre>
            <div className="mt-3 flex items-center justify-between text-xs text-slate-400">
              <span>{s.forks_count} forks</span>
              {user && (
                <Button size="sm" variant="ghost" onClick={() => void handleFork(s.id)}>
                  <GitFork className="w-3.5 h-3.5" /> Fork
                </Button>
              )}
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
