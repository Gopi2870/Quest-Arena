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

function PlaceholderPage({ title }: { title: string }) {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-8">
      <h1 className="text-2xl font-bold mb-2">{title}</h1>
      <p className="text-slate-400">Module loading...</p>
    </div>
  );
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/challenges" element={<ChallengesPage />} />
            <Route path="/challenges/:id" element={<ChallengeDetailPage />} />
            <Route path="/leaderboard" element={<LeaderboardPage />} />
            <Route path="/tournaments" element={<TournamentsPage />} />
            <Route path="/teams" element={<TeamsPage />} />
            <Route path="/ai" element={<AIStudioPage />} />
            <Route path="/organizations" element={<OrganizationsPage />} />
            <Route path="/billing" element={<PlaceholderPage title="Plans & Billing" />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
