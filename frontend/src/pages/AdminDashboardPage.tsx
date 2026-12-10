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

interface SecurityEventsPayload {
  abuse_alerts: Array<{ email: string; failed_attempts_15m: number; severity: string }>;
  recent_events: Array<{ id: number; action: string; resource_type: string; created_at: string }>;
}

interface OperationalHealth {
  status: string;
  database_connected: boolean;
  providers: { sandbox: string; ai: string; billing: string };
}

interface SecurityPosture {
  cors_wildcard_disabled: boolean;
  jwt_secret_configured: boolean;
  security_headers_enabled: boolean;
  ssrf_guard_enabled: boolean;
  upload_allowlist_enabled: boolean;
}

interface SystemTelemetry {
  uptime_seconds: number;
  total_requests: number;
  total_errors: number;
  error_rate: number;
}

export function AdminDashboardPage() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [flags, setFlags] = useState<Flag[]>([]);
  const [securityEvents, setSecurityEvents] = useState<SecurityEventsPayload | null>(null);
  const [opHealth, setOpHealth] = useState<OperationalHealth | null>(null);
  const [posture, setPosture] = useState<SecurityPosture | null>(null);
  const [telemetry, setTelemetry] = useState<SystemTelemetry | null>(null);
  const [deadLetterCount, setDeadLetterCount] = useState<number>(0);
  const [biRevenue, setBiRevenue] = useState<{
    active_subscriptions: number;
    invoice_revenue_cents: number;
    ticket_revenue_cents: number;
    total_revenue_cents: number;
  } | null>(null);
  const [orgComparison, setOrgComparison] = useState<
    Array<{ organization_id: number; name: string; member_count: number; total_member_xp: number }>
  >([]);
  const [error, setError] = useState("");

  const load = async () => {
    try {
      const [m, f, sec, health, pos, tel, dlq, rev, orgs] = await Promise.all([
        apiRequest<Metrics>("/admin/metrics"),
        apiRequest<Flag[]>("/admin/feature-flags"),
        apiRequest<SecurityEventsPayload>("/admin/security/events").catch(() => null),
        apiRequest<OperationalHealth>("/admin/health/operational").catch(() => null),
        apiRequest<SecurityPosture>("/security/v2/posture").catch(() => null),
        apiRequest<SystemTelemetry>("/system/metrics").catch(() => null),
        apiRequest<Array<{ id: number }>>("/jobs/admin/dead-letter").catch(() => []),
        apiRequest<{
          active_subscriptions: number;
          invoice_revenue_cents: number;
          ticket_revenue_cents: number;
          total_revenue_cents: number;
        }>("/analytics/v3/revenue").catch(() => null),
        apiRequest<{
          organizations: Array<{
            organization_id: number;
            name: string;
            member_count: number;
            total_member_xp: number;
          }>;
        }>("/analytics/v3/organizations/comparison").catch(() => ({ organizations: [] })),
      ]);
      setMetrics(m);
      setFlags(f);
      setSecurityEvents(sec);
      setOpHealth(health);
      setPosture(pos);
      setTelemetry(tel);
      setDeadLetterCount(dlq.length);
      setBiRevenue(rev);
      setOrgComparison(orgs.organizations || []);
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

      {opHealth && (
        <Card title="Operational Health" subtitle="Database connectivity and active external provider adapters.">
          <div className="flex flex-wrap gap-3 text-xs">
            <Badge tone={opHealth.database_connected ? "emerald" : "rose"}>
              DB: {opHealth.database_connected ? "Connected" : "Degraded"}
            </Badge>
            <Badge tone="indigo">Sandbox: {opHealth.providers?.sandbox ?? "unknown"}</Badge>
            <Badge tone="indigo">AI: {opHealth.providers?.ai ?? "unknown"}</Badge>
            <Badge tone="indigo">Billing: {opHealth.providers?.billing ?? "unknown"}</Badge>
          </div>
        </Card>
      )}

      {securityEvents && (
        <Card title="Security Events & Abuse Alerts">
          {securityEvents.abuse_alerts.length > 0 && (
            <div className="mb-3 space-y-1">
              {securityEvents.abuse_alerts.map((a) => (
                <Alert key={a.email} tone="error">
                  Brute-force alert: {a.email} ({a.failed_attempts_15m} failed logins in 15m)
                </Alert>
              ))}
            </div>
          )}
          <div className="space-y-2 text-xs">
            {securityEvents.recent_events.slice(0, 8).map((ev) => (
              <div key={ev.id} className="flex items-center justify-between p-2 rounded bg-slate-950 border border-slate-800">
                <span className="font-mono">{ev.action} ({ev.resource_type})</span>
                <span className="text-slate-500">{new Date(ev.created_at).toLocaleString()}</span>
              </div>
            ))}
          </div>
        </Card>
      )}

      {(posture || telemetry) && (
        <Card title="Security Posture & Runtime Telemetry" subtitle="Live runtime request counters, dead-letter queue status, and security controls.">
          <div className="flex flex-wrap gap-2 text-xs mb-3">
            {posture && (
              <>
                <Badge tone={posture.cors_wildcard_disabled ? "emerald" : "rose"}>
                  CORS Allowlist: {posture.cors_wildcard_disabled ? "Strict" : "Wildcard"}
                </Badge>
                <Badge tone={posture.ssrf_guard_enabled ? "emerald" : "slate"}>SSRF Guard: Active</Badge>
                <Badge tone={posture.upload_allowlist_enabled ? "emerald" : "slate"}>Upload Allowlist: Active</Badge>
              </>
            )}
            <Badge tone={deadLetterCount === 0 ? "emerald" : "rose"}>Dead-Letter Jobs: {deadLetterCount}</Badge>
          </div>
          {telemetry && (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
              <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                <div className="text-slate-400">Uptime</div>
                <div className="font-bold text-slate-100">{telemetry.uptime_seconds}s</div>
              </div>
              <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                <div className="text-slate-400">Total Requests</div>
                <div className="font-bold text-slate-100">{telemetry.total_requests}</div>
              </div>
              <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                <div className="text-slate-400">Total Errors</div>
                <div className="font-bold text-slate-100">{telemetry.total_errors}</div>
              </div>
              <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                <div className="text-slate-400">Error Rate</div>
                <div className="font-bold text-indigo-300">{(telemetry.error_rate * 100).toFixed(2)}%</div>
              </div>
            </div>
          )}
        </Card>
      )}

      {(biRevenue || orgComparison.length > 0) && (
        <Card title="Business Intelligence & Organization Benchmarks">
          {biRevenue && (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs mb-4">
              <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                <div className="text-slate-400">Active Subs</div>
                <div className="font-bold text-slate-100">{biRevenue.active_subscriptions}</div>
              </div>
              <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                <div className="text-slate-400">Invoices</div>
                <div className="font-bold text-emerald-400">${(biRevenue.invoice_revenue_cents / 100).toFixed(2)}</div>
              </div>
              <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                <div className="text-slate-400">Event Tickets</div>
                <div className="font-bold text-indigo-300">${(biRevenue.ticket_revenue_cents / 100).toFixed(2)}</div>
              </div>
              <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                <div className="text-slate-400">Total Revenue</div>
                <div className="font-bold text-amber-400">${(biRevenue.total_revenue_cents / 100).toFixed(2)}</div>
              </div>
            </div>
          )}
          {orgComparison.length > 0 && (
            <div className="space-y-1.5 text-xs">
              {orgComparison.slice(0, 5).map((org) => (
                <div
                  key={org.organization_id}
                  className="flex items-center justify-between p-2 rounded bg-slate-950 border border-slate-800"
                >
                  <span className="font-medium text-slate-200">
                    {org.name} ({org.member_count} members)
                  </span>
                  <span className="font-bold text-indigo-300">{org.total_member_xp} XP</span>
                </div>
              ))}
            </div>
          )}
        </Card>
      )}
    </div>
  );
}
