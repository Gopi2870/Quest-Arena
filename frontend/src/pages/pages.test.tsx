import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, it, expect } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import { LoginPage } from "./LoginPage";
import { RegisterPage } from "./RegisterPage";
import { DashboardPage } from "./DashboardPage";
import { ChallengesPage } from "./ChallengesPage";
import { LeaderboardPage } from "./LeaderboardPage";
import { BillingPage } from "./BillingPage";

function renderWithProviders(ui: React.ReactElement) {
  return render(
    <AuthProvider>
      <MemoryRouter>{ui}</MemoryRouter>
    </AuthProvider>
  );
}

describe("QuestArena Pages", () => {
  it("renders LoginPage and RegisterPage", () => {
    renderWithProviders(<LoginPage />);
    expect(screen.getByText("Welcome back")).toBeInTheDocument();

    renderWithProviders(<RegisterPage />);
    expect(screen.getByText("Join QuestArena")).toBeInTheDocument();
  });

  it("renders DashboardPage, ChallengesPage, LeaderboardPage, and BillingPage", () => {
    renderWithProviders(<DashboardPage />);
    expect(screen.getByText("Enter the QuestArena")).toBeInTheDocument();

    renderWithProviders(<ChallengesPage />);
    expect(screen.getByText("Challenge Arena")).toBeInTheDocument();

    renderWithProviders(<LeaderboardPage />);
    expect(screen.getByText("Global Leaderboard")).toBeInTheDocument();

    renderWithProviders(<BillingPage />);
    expect(screen.getByText("Plans & Billing")).toBeInTheDocument();
  });
});
