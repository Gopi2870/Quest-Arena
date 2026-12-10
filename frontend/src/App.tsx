import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { ToastProvider } from "./context/ToastContext";
import { ErrorBoundary } from "./components/ui/ErrorBoundary";
import { Layout } from "./components/Layout";
import { DashboardPage } from "./pages/DashboardPage";
import { LoginPage } from "./pages/LoginPage";
import { RegisterPage } from "./pages/RegisterPage";
import { ChallengesPage } from "./pages/ChallengesPage";
import { ChallengeDetailPage } from "./pages/ChallengeDetailPage";
import { LeaderboardPage } from "./pages/LeaderboardPage";
import { TeamsPage } from "./pages/TeamsPage";
import { TournamentsPage } from "./pages/TournamentsPage";
import { AIStudioPage } from "./pages/AIStudioPage";
import { OrganizationsPage } from "./pages/OrganizationsPage";
import { BillingPage } from "./pages/BillingPage";
import { LiveArenaPage } from "./pages/LiveArenaPage";
import { NotificationsPage } from "./pages/NotificationsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { UserProfilePage } from "./pages/UserProfilePage";
import { EvaluatorWorkspacePage } from "./pages/EvaluatorWorkspacePage";
import { OrganizerDashboardPage } from "./pages/OrganizerDashboardPage";
import { PortfolioPage } from "./pages/PortfolioPage";
import { AdminDashboardPage } from "./pages/AdminDashboardPage";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { DeveloperPortalPage } from "./pages/DeveloperPortalPage";
import { LandingPage } from "./pages/LandingPage";
import { QuestionBankPage } from "./pages/QuestionBankPage";
import { SeasonsPage } from "./pages/SeasonsPage";
import { StudyRoomsPage } from "./pages/StudyRoomsPage";
import { MentorshipPage } from "./pages/MentorshipPage";
import { PlaygroundPage } from "./pages/PlaygroundPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { ProtectedRoute } from "./components/ProtectedRoute";

export function App() {
  return (
    <ErrorBoundary>
      <ToastProvider>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/welcome" element={<LandingPage />} />
            <Route path="/question-bank" element={<QuestionBankPage />} />
            <Route path="/seasons" element={<SeasonsPage />} />
            <Route path="/study-rooms" element={<StudyRoomsPage />} />
            <Route path="/mentorship" element={<MentorshipPage />} />
            <Route path="/playground" element={<PlaygroundPage />} />
            <Route path="/arena" element={<LiveArenaPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/challenges" element={<ChallengesPage />} />
            <Route path="/challenges/:id" element={<ChallengeDetailPage />} />
            <Route path="/leaderboard" element={<LeaderboardPage />} />
            <Route path="/tournaments" element={<TournamentsPage />} />
            <Route path="/teams" element={<TeamsPage />} />
            <Route path="/ai" element={<AIStudioPage />} />
            <Route path="/organizations" element={<OrganizationsPage />} />
            <Route path="/billing" element={<BillingPage />} />
            <Route path="/profile/:username" element={<UserProfilePage />} />
            <Route
              path="/notifications"
              element={
                <ProtectedRoute>
                  <NotificationsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/settings"
              element={
                <ProtectedRoute>
                  <SettingsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/evaluator"
              element={
                <ProtectedRoute>
                  <EvaluatorWorkspacePage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/organizer"
              element={
                <ProtectedRoute>
                  <OrganizerDashboardPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/portfolio"
              element={
                <ProtectedRoute>
                  <PortfolioPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/admin"
              element={
                <ProtectedRoute allowedRoles={["admin"]}>
                  <AdminDashboardPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/analytics"
              element={
                <ProtectedRoute>
                  <AnalyticsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/developer"
              element={
                <ProtectedRoute>
                  <DeveloperPortalPage />
                </ProtectedRoute>
              }
            />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
        </AuthProvider>
      </ToastProvider>
    </ErrorBoundary>
  );
}

export default App;
