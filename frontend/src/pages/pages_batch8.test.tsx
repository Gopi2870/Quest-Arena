import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import { BillingPage } from "./BillingPage";

const mockUser = {
  id: 1,
  email: "bill8@questarena.dev",
  username: "bill8",
  full_name: "Bill Eight",
  bio: "",
  role: "user" as const,
  xp: 500,
  level: 5,
  streak_days: 3,
};

describe("Batch #8 Frontend Integration Tests", () => {
  afterEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("renders BillingPage summary metrics and upgrades plan", async () => {
    localStorage.setItem("qa_access_token", "test-token");
    let currentTier = "free";
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        if (url.includes("/auth/me")) {
          return new Response(JSON.stringify(mockUser), { status: 200 });
        }
        if (url.includes("/billing/plans")) {
          return new Response(
            JSON.stringify([
              { tier: "free", name: "Starter", price_monthly_cents: 0, monthly_ai_quota: 20, features: ["Public"] },
              { tier: "pro", name: "Pro Competitor", price_monthly_cents: 1900, monthly_ai_quota: 250, features: ["All 4 arenas"] },
            ]),
            { status: 200 }
          );
        }
        if (url.includes("/billing/subscription")) {
          return new Response(
            JSON.stringify({ tier: currentTier, status: "active", monthly_ai_quota: currentTier === "pro" ? 250 : 20 }),
            { status: 200 }
          );
        }
        if (url.includes("/billing/summary")) {
          return new Response(JSON.stringify({ total_invoices: 2, total_spent_cents: 11800 }), { status: 200 });
        }
        if (url.includes("/billing/checkout") && init?.method === "POST") {
          currentTier = "pro";
          return new Response(JSON.stringify({ tier: "pro", status: "active", monthly_ai_quota: 250 }), { status: 200 });
        }
        return new Response(JSON.stringify([]), { status: 200 });
      })
    );

    render(
      <MemoryRouter>
        <AuthProvider>
          <BillingPage />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Invoices: 2 · Total Spent: \$118\.00/)).toBeInTheDocument();
    });

    const upgradeBtns = screen.getAllByRole("button", { name: /Upgrade|Switch|Subscribe|Select/i });
    fireEvent.click(upgradeBtns[upgradeBtns.length - 1]);

    await waitFor(() => {
      expect(screen.getByText(/Switched to PRO plan!/i)).toBeInTheDocument();
    });
  });
});
