import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../../context/AuthContext";
import { Layout } from "../Layout";
import { ErrorBoundary } from "./ErrorBoundary";

function Boom(): JSX.Element {
  throw new Error("Simulated crash");
}

describe("ErrorBoundary and Layout NotificationFeedOut Integration", () => {
  afterEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("catches child render errors in ErrorBoundary", () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    render(
      <ErrorBoundary>
        <Boom />
      </ErrorBoundary>
    );
    expect(screen.getByText(/Something went wrong/i)).toBeInTheDocument();
    spy.mockRestore();
  });

  it("renders Layout unread badge from NotificationFeedOut object shape", async () => {
    localStorage.setItem("qa_access_token", "test-token");
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/auth/me")) {
          return new Response(
            JSON.stringify({
              id: 1,
              email: "u@questarena.dev",
              username: "u1",
              full_name: "User",
              bio: "",
              role: "user",
              xp: 100,
              level: 1,
              streak_days: 1,
            }),
            { status: 200 }
          );
        }
        if (url.includes("/notifications")) {
          return new Response(JSON.stringify({ unread_count: 4, items: [] }), { status: 200 });
        }
        return new Response(JSON.stringify({}), { status: 200 });
      })
    );

    render(
      <MemoryRouter initialEntries={["/"]}>
        <AuthProvider>
          <Layout />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByLabelText("4 unread notifications")).toBeInTheDocument();
    });
    expect(screen.getByText("Skip to main content")).toBeInTheDocument();
  });
});
