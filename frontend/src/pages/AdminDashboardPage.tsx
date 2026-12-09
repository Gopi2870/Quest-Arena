import { useEffect, useState } from "react";
import { ShieldAlert, ToggleLeft, ToggleRight } from "lucide-react";
import { apiRequest } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { Card } from "../components/ui/Card";

interface Metrics {
  users_count: number;
  challenges_count: number;
  submissions_count: number;
  organizations_count: number;
  revenue_cents: number;
  audit_events_count: number;
}

interface Flag {
  id: number;
  key: string;
  enabled: boolean;
  description: string;
}

export function AdminDashboardPage() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [flags, setFlags] = useState<Flag[]>([]);
  const [error, setError] = useState("");

  const load = async () => {
    try {
      const [m, f] = await Promise.all([
        apiRequest<Metrics>("/admin/metrics"),
        apiRequest<Flag[]>("/admin/feature-flags"),
      ]);
      setMetrics(m);
      setFlags(f);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Admin access required");
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const toggleFlag = async (flag: Flag) => {
    await apiRequest(`/admin/feature-flags/${flag.key}`, {
      method: "PUT",
      body: JSON.stringify({ enabled: !flag.enabled, description: flag.description }),
    });
    await load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <ShieldAlert className="w-6 h-6 text-rose-400" /> Super Admin Console
        </h1>
        <p className="text-slate-400 text-sm">Platform telemetry, feature flags, and governance controls.</p>
      </div>

      {error && <Alert tone="error">{error}</Alert>}

      {metrics && (
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
          <Card>
            <div className="text-xs text-slate-400">Users</div>
            <div className="text-xl font-bold">{metrics.users_count}</div>
          </Card>
          <Card>
            <div className="text-xs text-slate-400">Challenges</div>
            <div className="text-xl font-bold">{metrics.challenges_count}</div>
          </Card>
          <Card>
            <div className="text-xs text-slate-400">Submissions</div>
            <div className="text-xl font-bold">{metrics.submissions_count}</div>
          </Card>
          <Card>
            <div className="text-xs text-slate-400">Orgs</div>
            <div className="text-xl font-bold">{metrics.organizations_count}</div>
          </Card>
          <Card>
            <div className="text-xs text-slate-400">Revenue</div>
            <div className="text-xl font-bold text-emerald-400">${(metrics.revenue_cents / 100).toFixed(0)}</div>
          </Card>
          <Card>
            <div className="text-xs text-slate-400">Audit Events</div>
            <div className="text-xl font-bold">{metrics.audit_events_count}</div>
          </Card>
        </div>
      )}

      <Card title="Feature Flags" subtitle="Toggle platform capabilities in real time.">
        {flags.length === 0 ? (
          <p className="text-sm text-slate-400">No feature flags configured yet.</p>
        ) : (
          <div className="space-y-2">
            {flags.map((f) => (
              <div key={f.key} className="flex items-center justify-between p-3 rounded-lg bg-slate-950 border border-slate-800">
                <div>
                  <div className="font-mono text-sm font-semibold">{f.key}</div>
                  <div className="text-xs text-slate-400">{f.description}</div>
                </div>
                <button onClick={() => void toggleFlag(f)} className="flex items-center gap-2 text-sm">
                  <Badge tone={f.enabled ? "emerald" : "slate"}>{f.enabled ? "Enabled" : "Disabled"}</Badge>
                  {f.enabled ? <ToggleRight className="w-5 h-5 text-emerald-400" /> : <ToggleLeft className="w-5 h-5 text-slate-500" />}
                </button>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
