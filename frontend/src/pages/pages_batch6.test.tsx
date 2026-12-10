import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import { LeaderboardPage } from "./LeaderboardPage";
import { SettingsPage } from "./SettingsPage";

const mockUser = {
  id: 1,
  email: "batch6@questarena.dev",
  username: "batch6user",
  full_name: "Batch Six",
  bio: "Arena competitor",
  role: "user" as const,
  xp: 450,
  level: 4,
  streak_days: 5,
};

describe("Batch #6 Frontend Integration Tests", () => {
  afterEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("renders My Global Rank banner on LeaderboardPage for authenticated users", async () => {
    localStorage.setItem("qa_access_token", "test-token");
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/auth/me")) {
          return new Response(JSON.stringify(mockUser), { status: 200 });
        }
        if (url.includes("/gamification/leaderboard/me")) {
          return new Response(
            JSON.stringify({ rank: 2, total_users: 10, percentile: 20, xp_to_next_rank: 150 }),
            { status: 200 }
          );
        }
        if (url.includes("/gamification/leaderboard")) {
          return new Response(
            JSON.stringify([
              { rank: 1, user_id: 2, username: "leader", xp: 600, level: 5, streak_days: 9, badges_count: 3 },
              { rank: 2, user_id: 1, username: "batch6user", xp: 450, level: 4, streak_days: 5, badges_count: 2 },
            ]),
            { status: 200 }
          );
        }
        return new Response(JSON.stringify([]), { status: 200 });
      })
    );

    render(
      <MemoryRouter>
        <AuthProvider>
          <LeaderboardPage />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Your Global Rank:/)).toBeInTheDocument();
    });
    expect(screen.getByText(/of 10 \(Top 20%\)/)).toBeInTheDocument();
    expect(screen.getByText("150 XP to next rank")).toBeInTheDocument();
  });

  it("renders SettingsPage security data and creates an API key", async () => {
    localStorage.setItem("qa_access_token", "test-token");
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        if (url.includes("/auth/me")) {
          return new Response(JSON.stringify(mockUser), { status: 200 });
        }
        if (url.includes("/users/me/sessions")) {
          return new Response(
            JSON.stringify([
              {
                id: 10,
                ip_address: "127.0.0.1",
                user_agent: "VitestAgent",
                is_revoked: false,
                created_at: "2026-01-01T00:00:00Z",
              },
            ]),
            { status: 200 }
          );
        }
        if (url.includes("/users/me/api-keys") && init?.method === "POST") {
          return new Response(
            JSON.stringify({
              id: 22,
              name: "CI Key",
              key_prefix: "qa_live_",
              raw_key: "qa_live_secret_token_value",
              scopes: ["read"],
              created_at: "2026-01-01T00:00:00Z",
            }),
            { status: 201 }
          );
        }
        if (url.includes("/users/me/api-keys")) {
          return new Response(JSON.stringify([]), { status: 200 });
        }
        if (url.includes("/auth/login-history")) {
          return new Response(
            JSON.stringify([
              {
                id: 1,
                email: "batch6@questarena.dev",
                ip_address: "127.0.0.1",
                user_agent: "VitestAgent",
                status: "success",
                created_at: "2026-01-01T00:00:00Z",
              },
            ]),
            { status: 200 }
          );
        }
        if (url.includes("/auth/mfa/status")) {
          return new Response(JSON.stringify({ is_enabled: false }), { status: 200 });
        }
        return new Response(JSON.stringify([]), { status: 200 });
      })
    );

    render(
      <MemoryRouter>
        <AuthProvider>
          <SettingsPage />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("Active")).toBeInTheDocument();
    });

    const keyInput = screen.getByPlaceholderText(/Key label/i);
    fireEvent.change(keyInput, { target: { value: "CI Key" } });
    fireEvent.click(screen.getByRole("button", { name: /Generate Key/i }));

    await waitFor(() => {
      expect(screen.getByText(/qa_live_secret_token_value/)).toBeInTheDocument();
    });
  });
});
