import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import { Layout } from "../components/Layout";
import { ProtectedRoute } from "../components/ProtectedRoute";
import { AnalyticsPage } from "./AnalyticsPage";
import { AdminDashboardPage } from "./AdminDashboardPage";

describe("Phase 41 Frontend Integration & RBAC Tests", () => {
  afterEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("renders conversion funnel and category accuracy on AnalyticsPage from API", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/analytics/v2/conversion-funnel")) {
          return new Response(
            JSON.stringify({
              overall: {
                registrations: 40,
                submissions: 30,
                passed: 24,
                submission_conversion_percent: 75,
                pass_conversion_percent: 80,
              },
            }),
            { status: 200 }
          );
        }
        if (url.includes("/analytics/v2/category-accuracy")) {
          return new Response(
            JSON.stringify({
              categories: [
                { category: "coding", submissions: 20, passed: 16, pass_rate_percent: 80, average_score: 88.5 },
              ],
            }),
            { status: 200 }
          );
        }
        return new Response(JSON.stringify({ series: [], categories: [], entries: [] }), { status: 200 });
      })
    );

    render(
      <MemoryRouter>
        <AnalyticsPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("Platform Challenge Conversion Funnel")).toBeInTheDocument();
    });
    expect(screen.getByText("80%")).toBeInTheDocument();
    expect(screen.getByText("Platform Category Accuracy")).toBeInTheDocument();
    expect(screen.getByText(/80% pass/)).toBeInTheDocument();
  });

  it("renders security posture and runtime telemetry on AdminDashboardPage", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/admin/metrics")) {
          return new Response(
            JSON.stringify({
              users_count: 10,
              challenges_count: 5,
              submissions_count: 25,
              organizations_count: 2,
              revenue_cents: 1900,
              audit_events_count: 12,
            }),
            { status: 200 }
          );
        }
        if (url.includes("/admin/feature-flags")) {
          return new Response(JSON.stringify([]), { status: 200 });
        }
        if (url.includes("/security/v2/posture")) {
          return new Response(
            JSON.stringify({
              cors_wildcard_disabled: true,
              jwt_secret_configured: true,
              security_headers_enabled: true,
              ssrf_guard_enabled: true,
              upload_allowlist_enabled: true,
            }),
            { status: 200 }
          );
        }
        if (url.includes("/system/metrics")) {
          return new Response(
            JSON.stringify({ uptime_seconds: 120, total_requests: 50, total_errors: 1, error_rate: 0.02 }),
            { status: 200 }
          );
        }
        if (url.includes("/admin/health/operational")) {
          return new Response(
            JSON.stringify({
              status: "ok",
              database_connected: true,
              providers: { sandbox: "local", ai: "heuristic", billing: "mock" },
            }),
            { status: 200 }
          );
        }
        if (url.includes("/admin/security/events")) {
          return new Response(JSON.stringify({ abuse_alerts: [], recent_events: [] }), { status: 200 });
        }
        return new Response(JSON.stringify([]), { status: 200 });
      })
    );

    render(
      <MemoryRouter>
        <AdminDashboardPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("Security Posture & Runtime Telemetry")).toBeInTheDocument();
    });
    expect(screen.getByText("CORS Allowlist: Strict")).toBeInTheDocument();
    expect(screen.getByText("SSRF Guard: Active")).toBeInTheDocument();
    expect(screen.getByText("Dead-Letter Jobs: 0")).toBeInTheDocument();
  });

  it("blocks non-admin user from admin-only ProtectedRoute", async () => {
    localStorage.setItem("qa_access_token", "fake-token");
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            id: 2,
            email: "user@questarena.dev",
            username: "regular_user",
            full_name: "Regular User",
            role: "user",
            bio: "",
            xp: 100,
            level: 1,
            streak_days: 1,
            is_active: true,
          }),
          { status: 200 }
        )
      )
    );

    render(
      <MemoryRouter>
        <AuthProvider>
          <ProtectedRoute allowedRoles={["admin"]}>
            <div>Secret Admin Panel</div>
          </ProtectedRoute>
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole("alert")).toBeInTheDocument();
    });
    expect(screen.getByText("Access Restricted")).toBeInTheDocument();
    expect(screen.queryByText("Secret Admin Panel")).not.toBeInTheDocument();
  });

  it("renders unread notification badge and Aptitude nav link in Layout", async () => {
    localStorage.setItem("qa_access_token", "fake-token");
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/auth/me")) {
          return new Response(
            JSON.stringify({
              id: 2,
              email: "u@questarena.dev",
              username: "badge_user",
              full_name: "Badge User",
              role: "user",
              bio: "",
              xp: 100,
              level: 1,
              streak_days: 1,
              is_active: true,
            }),
            { status: 200 }
          );
        }
        if (url.includes("/notifications")) {
          return new Response(
            JSON.stringify([{ is_read: false }, { is_read: false }, { is_read: true }]),
            { status: 200 }
          );
        }
        return new Response(JSON.stringify([]), { status: 200 });
      })
    );

    render(
      <MemoryRouter>
        <AuthProvider>
          <Layout />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByLabelText("2 unread notifications")).toBeInTheDocument();
    });
    expect(screen.getByRole("link", { name: "Aptitude" })).toHaveAttribute("href", "/aptitude");
  });
});
