import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import { SettingsPage } from "./SettingsPage";

const mockUser = {
  id: 1,
  email: "b10@questarena.dev",
  username: "b10user",
  full_name: "Batch Ten",
  bio: "",
  role: "user" as const,
  xp: 100,
  level: 2,
  streak_days: 1,
};

describe("Batch #10 Frontend Integration Tests", () => {
  afterEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("renders SettingsPage security posture score from /security/v2/my-checklist", async () => {
    localStorage.setItem("qa_access_token", "test-token");
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/auth/me")) {
          return new Response(JSON.stringify(mockUser), { status: 200 });
        }
        if (url.includes("/auth/mfa/status")) {
          return new Response(JSON.stringify({ is_enabled: false }), { status: 200 });
        }
        if (url.includes("/security/v2/my-checklist")) {
          return new Response(
            JSON.stringify({
              score: 75,
              recommendations: ["Enable TOTP multi-factor authentication."],
            }),
            { status: 200 }
          );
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
      expect(screen.getByText("Security Score: 75/100")).toBeInTheDocument();
    });
  });
});
