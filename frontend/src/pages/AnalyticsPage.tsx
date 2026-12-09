import { useEffect, useState } from "react";
import { BarChart3, Download } from "lucide-react";
import { apiRequest, getStoredToken } from "../api/client";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";

interface TimelinePoint {
  date: string;
  submissions: number;
  passed: number;
  xp: number;
}

interface MatrixRow {
  category: string;
  attempts: number;
  passed: number;
  pass_rate: number;
  average_score: number;
}

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1";

export function AnalyticsPage() {
  const [series, setSeries] = useState<TimelinePoint[]>([]);
  const [matrix, setMatrix] = useState<MatrixRow[]>([]);

  useEffect(() => {
    void apiRequest<{ series: TimelinePoint[] }>("/analytics/user/timeline").then((r) => setSeries(r.series)).catch(() => {});
    void apiRequest<{ categories: MatrixRow[] }>("/analytics/user/matrix").then((r) => setMatrix(r.categories)).catch(() => {});
  }, []);

  const handleDownloadCsv = async () => {
    const token = getStoredToken();
    const res = await fetch(`${API_BASE}/analytics/export/submissions.csv`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    const text = await res.text();
    const blob = new Blob([text], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "questarena_submissions.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <BarChart3 className="w-6 h-6 text-indigo-400" /> Analytics & Reporting
          </h1>
          <p className="text-slate-400 text-sm">Performance trends across all 4 arenas with CSV export.</p>
        </div>
        <Button variant="secondary" onClick={() => void handleDownloadCsv()}>
          <Download className="w-4 h-4" /> Export Submissions CSV
        </Button>
      </div>

      <Card title="Category Performance Matrix">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          {matrix.map((row) => (
            <div key={row.category} className="p-4 rounded-xl bg-slate-950 border border-slate-800 space-y-2">
              <div className="text-sm font-bold uppercase text-indigo-300">{row.category}</div>
              <div className="text-2xl font-extrabold">{row.pass_rate}%</div>
              <div className="text-xs text-slate-400">
                {row.passed}/{row.attempts} passed • Avg {row.average_score}
              </div>
              <div className="h-1.5 w-full rounded-full bg-slate-800 overflow-hidden">
                <div className="h-full bg-emerald-500" style={{ width: `${row.pass_rate}%` }} />
              </div>
            </div>
          ))}
        </div>
      </Card>

      <Card title="30-Day Activity Timeline">
        {series.length === 0 ? (
          <p className="text-sm text-slate-400">Complete challenges to populate your activity timeline.</p>
        ) : (
          <div className="space-y-2 text-sm">
            {series.map((pt) => (
              <div key={pt.date} className="flex items-center justify-between p-3 rounded-lg bg-slate-950 border border-slate-800">
                <span className="font-mono text-slate-300">{pt.date}</span>
                <span>{pt.submissions} submissions ({pt.passed} passed)</span>
                <span className="font-bold text-amber-400">+{pt.xp} XP</span>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
