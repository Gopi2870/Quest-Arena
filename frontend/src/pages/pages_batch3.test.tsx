import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import { DeveloperPortalPage } from "./DeveloperPortalPage";
import { PlaygroundPage } from "./PlaygroundPage";
import { QuestionBankPage } from "./QuestionBankPage";

describe("Batch #3 Frontend Integration Tests", () => {
  afterEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("loads starter templates in PlaygroundPage and applies selected template", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/snippets/templates")) {
          return new Response(
            JSON.stringify([
              {
                id: "py-two-sum",
                title: "Two Sum (Hash Map)",
                language: "python",
                complexity: "O(n) time / O(n) space",
                stdin: "2 7 11 15\n9",
                code: "print('two sum')",
              },
            ]),
            { status: 200 }
          );
        }
        if (url.includes("/coding/languages")) {
          return new Response(
            JSON.stringify([{ id: "python", name: "Python", starter: "print(1)", local_supported: true }]),
            { status: 200 }
          );
        }
        if (url.includes("/coding/providers/health")) {
          return new Response(JSON.stringify({ active_provider: "local" }), { status: 200 });
        }
        return new Response(JSON.stringify([]), { status: 200 });
      })
    );

    render(
      <MemoryRouter>
        <AuthProvider>
          <PlaygroundPage />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Two Sum \(Hash Map\)/)).toBeInTheDocument();
    });
    fireEvent.click(screen.getByText(/Two Sum \(Hash Map\)/));
    expect(screen.getByText(/Loaded Two Sum/)).toBeInTheDocument();
  });

  it("renders QuestionBankPage stats badge from /question-bank/stats", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/question-bank/stats")) {
          return new Response(JSON.stringify({ total: 12, by_difficulty: { hard: 4 } }), { status: 200 });
        }
        if (url.includes("/aptitude/domains")) {
          return new Response(JSON.stringify([{ id: "numerical", name: "Numerical", description: "Math" }]), {
            status: 200,
          });
        }
        return new Response(JSON.stringify([]), { status: 200 });
      })
    );

    render(
      <MemoryRouter>
        <AuthProvider>
          <QuestionBankPage />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("12 total")).toBeInTheDocument();
    });
  });

  it("renders DeveloperPortalPage webhook controls with Rotate Secret and Pause", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith("/webhooks")) {
          return new Response(
            JSON.stringify([
              { id: 1, url: "https://example.com/hook", events: ["xp.awarded"], is_active: true },
            ]),
            { status: 200 }
          );
        }
        return new Response(JSON.stringify([]), { status: 200 });
      })
    );

    render(
      <MemoryRouter>
        <DeveloperPortalPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("https://example.com/hook")).toBeInTheDocument();
    });
    expect(screen.getByText("Rotate Secret")).toBeInTheDocument();
    expect(screen.getByText("Pause")).toBeInTheDocument();
  });
});
