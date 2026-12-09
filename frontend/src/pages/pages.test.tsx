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
import { QuestionBankPage } from "./QuestionBankPage";
import { LiveArenaPage } from "./LiveArenaPage";
import { TeamsPage } from "./TeamsPage";
import { TournamentsPage } from "./TournamentsPage";
import { AIStudioPage } from "./AIStudioPage";
import { OrganizationsPage } from "./OrganizationsPage";
import { AnalyticsPage } from "./AnalyticsPage";
import { DeveloperPortalPage } from "./DeveloperPortalPage";
import { NotificationsPage } from "./NotificationsPage";
import { AdminDashboardPage } from "./AdminDashboardPage";
import { SeasonsPage } from "./SeasonsPage";
import { EvaluatorWorkspacePage } from "./EvaluatorWorkspacePage";
import { OrganizerDashboardPage } from "./OrganizerDashboardPage";
import { PortfolioPage } from "./PortfolioPage";
import { SettingsPage } from "./SettingsPage";
import { StudyRoomsPage } from "./StudyRoomsPage";
import { MentorshipPage } from "./MentorshipPage";
import { PlaygroundPage } from "./PlaygroundPage";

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

  it("renders DashboardPage, ChallengesPage, LeaderboardPage, BillingPage, and QuestionBankPage", () => {
    renderWithProviders(<DashboardPage />);
    expect(screen.getByText("Enter the QuestArena")).toBeInTheDocument();

    renderWithProviders(<ChallengesPage />);
    expect(screen.getByText("Challenge Arena")).toBeInTheDocument();

    renderWithProviders(<LeaderboardPage />);
    expect(screen.getByText("Global Leaderboard")).toBeInTheDocument();

    renderWithProviders(<BillingPage />);
    expect(screen.getByText("Plans & Billing")).toBeInTheDocument();

    renderWithProviders(<QuestionBankPage />);
    expect(screen.getByText("Question Bank")).toBeInTheDocument();
  });

  it("renders LiveArenaPage, TeamsPage, TournamentsPage, AIStudioPage, and OrganizationsPage", () => {
    renderWithProviders(<LiveArenaPage />);
    expect(screen.getByText("Live Multiplayer Arena")).toBeInTheDocument();

    renderWithProviders(<TeamsPage />);
    expect(screen.getByText("Teams")).toBeInTheDocument();

    renderWithProviders(<TournamentsPage />);
    expect(screen.getByText("Tournaments")).toBeInTheDocument();

    renderWithProviders(<AIStudioPage />);
    expect(screen.getByText(/AI Coach/)).toBeInTheDocument();

    renderWithProviders(<OrganizationsPage />);
    expect(screen.getByText(/Organization Portals/)).toBeInTheDocument();
  });

  it("renders AnalyticsPage, DeveloperPortalPage, NotificationsPage, and AdminDashboardPage", () => {
    renderWithProviders(<AnalyticsPage />);
    expect(screen.getByText("Analytics & Reporting")).toBeInTheDocument();

    renderWithProviders(<DeveloperPortalPage />);
    expect(screen.getByText("Developer Webhooks")).toBeInTheDocument();

    renderWithProviders(<NotificationsPage />);
    expect(screen.getByText("Notifications")).toBeInTheDocument();

    renderWithProviders(<AdminDashboardPage />);
    expect(screen.getByText("Super Admin Console")).toBeInTheDocument();

    renderWithProviders(<SeasonsPage />);
    expect(screen.getByText("Competitive Seasons")).toBeInTheDocument();

    renderWithProviders(<EvaluatorWorkspacePage />);
    expect(screen.getByText("Evaluator Workspace")).toBeInTheDocument();

    renderWithProviders(<OrganizerDashboardPage />);
    expect(screen.getByText("Organizer Studio")).toBeInTheDocument();

    renderWithProviders(<PortfolioPage />);
    expect(screen.getByText("Loading portfolio...")).toBeInTheDocument();

    renderWithProviders(<SettingsPage />);
    expect(screen.getByText("Account & Security Settings")).toBeInTheDocument();

    renderWithProviders(<StudyRoomsPage />);
    expect(screen.getByText("Collaborative Study Rooms")).toBeInTheDocument();

    renderWithProviders(<MentorshipPage />);
    expect(screen.getByText("Peer Mentorship")).toBeInTheDocument();

    renderWithProviders(<PlaygroundPage />);
    expect(screen.getByText("Code Playground")).toBeInTheDocument();
  });

  it("renders Phase 2-16 upgraded sections (Billing events, Notifications DM, Settings MFA)", () => {
    renderWithProviders(<BillingPage />);
    expect(screen.getByText("Hosted Paid Events & Tickets")).toBeInTheDocument();

    renderWithProviders(<NotificationsPage />);
    expect(screen.getByText("Direct Messages")).toBeInTheDocument();

    renderWithProviders(<SettingsPage />);
    expect(screen.getByText("Email Verification & MFA")).toBeInTheDocument();
  });
});
