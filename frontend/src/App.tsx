import { lazy, Suspense } from "react";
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
import { LiveArenaPage } from "./pages/LiveArenaPage";
import { NotificationsPage } from "./pages/NotificationsPage";
import { UserProfilePage } from "./pages/UserProfilePage";
const AIStudioPage = lazy(() => import("./pages/AIStudioPage").then((m) => ({ default: m.AIStudioPage })));
const OrganizationsPage = lazy(() =>
  import("./pages/OrganizationsPage").then((m) => ({ default: m.OrganizationsPage }))
);
const BillingPage = lazy(() => import("./pages/BillingPage").then((m) => ({ default: m.BillingPage })));
const SettingsPage = lazy(() => import("./pages/SettingsPage").then((m) => ({ default: m.SettingsPage })));
const EvaluatorWorkspacePage = lazy(() =>
  import("./pages/EvaluatorWorkspacePage").then((m) => ({ default: m.EvaluatorWorkspacePage }))
);
const OrganizerDashboardPage = lazy(() =>
  import("./pages/OrganizerDashboardPage").then((m) => ({ default: m.OrganizerDashboardPage }))
);
const PortfolioPage = lazy(() => import("./pages/PortfolioPage").then((m) => ({ default: m.PortfolioPage })));
const AdminDashboardPage = lazy(() =>
  import("./pages/AdminDashboardPage").then((m) => ({ default: m.AdminDashboardPage }))
);
const AptitudeWorkspacePage = lazy(() =>
  import("./pages/AptitudeWorkspacePage").then((m) => ({ default: m.AptitudeWorkspacePage }))
);
const AnalyticsPage = lazy(() => import("./pages/AnalyticsPage").then((m) => ({ default: m.AnalyticsPage })));
const DeveloperPortalPage = lazy(() =>
  import("./pages/DeveloperPortalPage").then((m) => ({ default: m.DeveloperPortalPage }))
);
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
            <Suspense fallback={<div className="p-8 text-sm text-slate-400">Loading workspace...</div>}>
              <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/welcome" element={<LandingPage />} />
            <Route path="/question-bank" element={<QuestionBankPage />} />
            <Route path="/seasons" element={<SeasonsPage />} />
            <Route path="/study-rooms" element={<StudyRoomsPage />} />
            <Route path="/mentorship" element={<MentorshipPage />} />
            <Route path="/playground" element={<PlaygroundPage />} />
            <Route path="/aptitude" element={<AptitudeWorkspacePage />} />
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
            </Suspense>
      </BrowserRouter>
        </AuthProvider>
      </ToastProvider>
    </ErrorBoundary>
  );
}

export default App;
