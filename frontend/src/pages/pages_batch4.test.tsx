import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import { PortfolioPage } from "./PortfolioPage";
import { SeasonsPage } from "./SeasonsPage";

const mockUser = {
  id: 1,
  email: "tester@questarena.dev",
  username: "tester",
  full_name: "Tester",
  bio: "",
  role: "user" as const,
  xp: 250,
  level: 3,
  streak_days: 2,
};

describe("Batch #4 Frontend Integration Tests", () => {
  afterEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("renders SeasonsPage Claim Season Reward for ended season and triggers claim", async () => {
    localStorage.setItem("qa_access_token", "test-token");
    const fetchMock = vi.fn().mockImplementation(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/auth/me")) {
        return new Response(JSON.stringify(mockUser), { status: 200 });
      }
      if (url.endsWith("/seasons")) {
        return new Response(
          JSON.stringify([
            { id: 7, name: "Winter Split", slug: "winter-split", xp_multiplier: 2.0, is_active: false },
          ]),
          { status: 200 }
        );
      }
      if (url.includes("/seasons/7/leaderboard")) {
        return new Response(
          JSON.stringify([{ rank: 1, user_id: 1, username: "tester", season_xp: 200, wins: 2, rank_tier: "Silver" }]),
          { status: 200 }
        );
      }
      if (url.includes("/seasons/7/claim-reward")) {
        return new Response(
          JSON.stringify({ season_id: 7, rank_tier: "Silver", reward_xp: 100, awarded: true, total_xp: 350 }),
          { status: 200 }
        );
      }
      return new Response(JSON.stringify([]), { status: 200 });
    });
    vi.stubGlobal("fetch", fetchMock);

    render(
      <MemoryRouter>
        <AuthProvider>
          <SeasonsPage />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("Claim Season Reward")).toBeInTheDocument();
    });
    fireEvent.click(screen.getByText("Claim Season Reward"));
    await waitFor(() => {
      expect(screen.getByText(/Claimed \+100 XP for Silver tier!/)).toBeInTheDocument();
    });
  });

  it("renders Printable Credential link on PortfolioPage", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/portfolio/me")) {
          return new Response(
            JSON.stringify({
              username: "tester",
              full_name: "Tester",
              xp: 250,
              level: 3,
              streak_days: 2,
              certificates: [
                {
                  id: 1,
                  title: "QuestArena Mastery: Graphs",
                  verification_code: "QA-123456",
                  issued_at: "2026-12-10T00:00:00Z",
                },
              ],
              badges: [],
            }),
            { status: 200 }
          );
        }
        if (url.includes("/portfolio/settings")) {
          return new Response(
            JSON.stringify({ is_public: true, headline: "", github_username: "", skills: [] }),
            { status: 200 }
          );
        }
        return new Response(JSON.stringify({}), { status: 200 });
      })
    );

    render(
      <MemoryRouter>
        <PortfolioPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Printable Credential/)).toBeInTheDocument();
    });
  });
});
