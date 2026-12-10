import React from "react";
import { Navigate } from "react-router-dom";
import { useAuth, User } from "../context/AuthContext";

interface ProtectedRouteProps {
  children: React.ReactNode;
  allowedRoles?: User["role"][];
}

export function ProtectedRoute({ children, allowedRoles }: ProtectedRouteProps) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div role="status" className="text-slate-400 p-8 text-sm">
        Loading session...
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return (
      <div role="alert" className="rounded-xl border border-rose-800/70 bg-rose-950/40 p-6 text-rose-200">
        <h2 className="text-lg font-semibold mb-1">Access Restricted</h2>
        <p className="text-sm text-rose-300/90">
          Your account role ({user.role}) does not have permission to view this workspace.
        </p>
      </div>
    );
  }
  return <>{children}</>;
}
