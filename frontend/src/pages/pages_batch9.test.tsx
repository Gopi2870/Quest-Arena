import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import { QuestionBankPage } from "./QuestionBankPage";

describe("Batch #9 Frontend Integration Tests", () => {
  afterEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("loads a randomized question set on QuestionBankPage", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/question-bank/random-set")) {
          return new Response(
            JSON.stringify([
              {
                id: 99,
                category: "quiz",
                difficulty: "medium",
                topic: "graphs",
                prompt: "Which traversal uses a queue?",
                options: ["BFS", "DFS"],
                usage_count: 2,
              },
            ]),
            { status: 200 }
          );
        }
        if (url.includes("/question-bank/stats")) {
          return new Response(JSON.stringify({ total: 10, by_difficulty: { medium: 10 } }), { status: 200 });
        }
        if (url.includes("/question-bank")) {
          return new Response(
            JSON.stringify([
              {
                id: 1,
                category: "quiz",
                difficulty: "easy",
                topic: "basics",
                prompt: "Initial question?",
                options: ["Yes", "No"],
                usage_count: 0,
              },
            ]),
            { status: 200 }
          );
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
      expect(screen.getByText("Initial question?")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Random Set/i }));

    await waitFor(() => {
      expect(screen.getByText("Which traversal uses a queue?")).toBeInTheDocument();
    });
    expect(screen.getByText("Loaded 1 randomized practice question(s).")).toBeInTheDocument();
  });
});
