import React, { useEffect, useState } from "react";
import { Award, CheckCircle2, GraduationCap, Search } from "lucide-react";
import { apiRequest } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { EmptyState } from "../components/ui/EmptyState";

interface PortfolioData {
  username: string;
  full_name: string;
  xp: number;
  level: number;
  streak_days: number;
  certificates: Array<{ id: number; title: string; verification_code: string; issued_at: string }>;
  badges: Array<{ code: string; name: string; description: string }>;
}

export function PortfolioPage() {
  const [data, setData] = useState<PortfolioData | null>(null);
  const [isPublic, setIsPublic] = useState(true);
  const [headline, setHeadline] = useState("");
  const [githubUsername, setGithubUsername] = useState("");
  const [skillsText, setSkillsText] = useState("");
  const [verifyCode, setVerifyCode] = useState("");
  const [verifyMsg, setVerifyMsg] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    void apiRequest<PortfolioData>("/portfolio/me").then(setData).catch(() => {});
    void apiRequest<{
      is_public: boolean;
      headline: string;
      github_username: string;
      skills: string[];
    }>("/portfolio/settings")
      .then((s) => {
        setIsPublic(s.is_public);
        setHeadline(s.headline);
        setGithubUsername(s.github_username);
        setSkillsText((s.skills || []).join(", "));
      })
      .catch(() => {});
  }, []);

  const handleSaveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/portfolio/settings", {
      method: "PUT",
      body: JSON.stringify({
        is_public: isPublic,
        headline,
        github_username: githubUsername,
        skills: skillsText.split(",").map((s) => s.trim()).filter(Boolean),
      }),
    });
    setNotice("Portfolio settings saved.");
  };

  const handleVerifyCert = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!verifyCode.trim()) return;
    try {
      const res = await apiRequest<{ valid: boolean; title: string; holder_username: string }>(
        `/portfolio/certificates/verify/${verifyCode.trim()}`
      );
      setVerifyMsg(`Valid certificate: "${res.title}" awarded to @${res.holder_username}`);
    } catch {
      setVerifyMsg("Certificate code not found.");
    }
  };

  if (!data) {
    return <div className="text-slate-400">Loading portfolio...</div>;
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <GraduationCap className="w-6 h-6 text-indigo-400" /> Verified Portfolio & Certificates
        </h1>
        <p className="text-slate-400 text-sm">Cryptographically verifiable achievements and skill credentials.</p>
      </div>

      <Card title={data.full_name || data.username} subtitle={`@${data.username} • Level ${data.level}`}>
        <div className="flex gap-6 text-sm">
          <div>
            <span className="text-slate-400">Total XP:</span> <span className="font-bold text-amber-400">{data.xp}</span>
          </div>
          <div>
            <span className="text-slate-400">Streak:</span> <span className="font-bold">{data.streak_days}d</span>
          </div>
        </div>
      </Card>

      <div>
        <h2 className="text-lg font-semibold mb-3">Certificates</h2>
        {data.certificates.length === 0 ? (
          <EmptyState title="No certificates yet" description="Pass challenges to claim verifiable certificates." />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {data.certificates.map((c) => (
              <Card key={c.id}>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="font-semibold">{c.title}</div>
                    <div className="text-xs font-mono text-emerald-400 mt-1 flex items-center gap-1">
                      <CheckCircle2 className="w-3.5 h-3.5" /> {c.verification_code}
                    </div>
                    <a
                      href={`${import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1"}/portfolio/certificates/${c.verification_code}/printable`}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-block text-xs text-indigo-400 hover:underline mt-2"
                    >
                      Printable Credential ↗
                    </a>
                  </div>
                  <Badge tone="emerald">Verified</Badge>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>

      <div>
        <h2 className="text-lg font-semibold mb-3 flex items-center gap-2">
          <Award className="w-5 h-5 text-amber-400" /> Unlocked Badges ({data.badges.length})
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {data.badges.map((b) => (
            <Card key={b.code}>
              <div className="font-semibold">{b.name}</div>
              <p className="text-xs text-slate-400 mt-1">{b.description}</p>
            </Card>
          ))}
        </div>
      </div>

      {notice && <Alert tone="success">{notice}</Alert>}

      <Card title="Portfolio Sharing & GitHub Integration" subtitle="Control public visibility and showcase your skills.">
        <form onSubmit={handleSaveSettings} className="space-y-3 text-sm">
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={isPublic} onChange={(e) => setIsPublic(e.target.checked)} />
            <span>Make my portfolio publicly shareable</span>
          </label>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <input
              type="text"
              value={headline}
              onChange={(e) => setHeadline(e.target.value)}
              placeholder="Headline (e.g. Systems & ML Engineer)"
              className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700"
            />
            <input
              type="text"
              value={githubUsername}
              onChange={(e) => setGithubUsername(e.target.value)}
              placeholder="GitHub username"
              className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700"
            />
          </div>
          <input
            type="text"
            value={skillsText}
            onChange={(e) => setSkillsText(e.target.value)}
            placeholder="Skills (comma-separated, e.g. Python, FastAPI, React)"
            className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700"
          />
          <Button type="submit" size="sm">Save Portfolio Settings</Button>
        </form>
      </Card>

      <Card title="Verify a Certificate" subtitle="Enter a QA-... verification code to validate authenticity.">
        <form onSubmit={handleVerifyCert} className="flex gap-2">
          <input
            type="text"
            value={verifyCode}
            onChange={(e) => setVerifyCode(e.target.value)}
            placeholder="QA-..."
            className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
          />
          <Button type="submit" size="sm" variant="secondary">
            <Search className="w-4 h-4" /> Verify
          </Button>
        </form>
        {verifyMsg && <div className="mt-3 text-xs text-indigo-300">{verifyMsg}</div>}
      </Card>
    </div>
  );
}
