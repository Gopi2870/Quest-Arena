import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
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

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<DashboardPage />} />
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
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
