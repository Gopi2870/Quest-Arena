import { Link } from "react-router-dom";
import { Compass } from "lucide-react";

export function NotFoundPage() {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center text-center px-4">
      <div className="rounded-full bg-indigo-500/10 p-4 text-indigo-400 mb-4">
        <Compass className="h-10 w-10" />
      </div>
      <h1 className="text-3xl font-bold text-white mb-2">404 — Arena Sector Not Found</h1>
      <p className="text-sm text-slate-400 max-w-md mb-6">
        The route you requested does not exist or has moved. Return to the main dashboard or browse live challenges.
      </p>
      <div className="flex items-center gap-3">
        <Link
          to="/"
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 transition"
        >
          Go to Dashboard
        </Link>
        <Link
          to="/challenges"
          className="rounded-lg border border-slate-700 px-4 py-2 text-sm font-medium text-slate-200 hover:bg-slate-800 transition"
        >
          Browse Challenges
        </Link>
      </div>
    </div>
  );
}
