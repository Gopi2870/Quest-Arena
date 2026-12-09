import { useEffect, useState } from "react";
import { Award, CheckCircle2, GraduationCap } from "lucide-react";
import { apiRequest } from "../api/client";
import { Badge } from "../components/ui/Badge";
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

  useEffect(() => {
    void apiRequest<PortfolioData>("/portfolio/me").then(setData).catch(() => {});
  }, []);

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
    </div>
  );
}
