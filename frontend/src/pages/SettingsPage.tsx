import React, { useEffect, useState } from "react";
import { Key, Shield, Trash2, UserCheck } from "lucide-react";
import { apiRequest } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { useAuth } from "../context/AuthContext";

interface SessionItem {
  id: number;
  ip_address: string;
  user_agent: string;
  is_revoked: boolean;
  created_at: string;
}

interface APIKeyItem {
  id: number;
  name: string;
  key_prefix: string;
  scopes: string[];
  created_at: string;
}

export function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [bio, setBio] = useState(user?.bio || "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [sessions, setSessions] = useState<SessionItem[]>([]);
  const [apiKeys, setApiKeys] = useState<APIKeyItem[]>([]);
  const [keyName, setKeyName] = useState("");
  const [newRawKey, setNewRawKey] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  const loadSecurity = async () => {
    const [s, k] = await Promise.all([
      apiRequest<SessionItem[]>("/users/me/sessions"),
      apiRequest<APIKeyItem[]>("/users/me/api-keys"),
    ]);
    setSessions(s);
    setApiKeys(k);
  };

  useEffect(() => {
    void loadSecurity().catch(() => {});
  }, []);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    await apiRequest("/auth/me", {
      method: "PATCH",
      body: JSON.stringify({ full_name: fullName, bio }),
    });
    await refreshUser();
    setNotice("Profile updated.");
  };

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiRequest("/users/me/change-password", {
        method: "POST",
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      });
      setCurrentPassword("");
      setNewPassword("");
      setNotice("Password updated successfully.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Password change failed");
    }
  };

  const handleCreateKey = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiRequest<APIKeyItem & { raw_key: string }>("/users/me/api-keys", {
      method: "POST",
      body: JSON.stringify({ name: keyName, scopes: ["read", "submit"] }),
    });
    setNewRawKey(res.raw_key);
    setKeyName("");
    await loadSecurity();
  };

  const handleRevokeKey = async (id: number) => {
    await apiRequest(`/users/me/api-keys/${id}`, { method: "DELETE" });
    await loadSecurity();
  };

  const handleRevokeSession = async (id: number) => {
    await apiRequest(`/users/me/sessions/${id}/revoke`, { method: "POST" });
    await loadSecurity();
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Shield className="w-6 h-6 text-indigo-400" /> Account & Security Settings
        </h1>
        <p className="text-slate-400 text-sm">Manage your profile, password, active sessions, and developer API keys.</p>
      </div>

      {notice && <Alert tone="success">{notice}</Alert>}
      {error && <Alert tone="error">{error}</Alert>}

      <Card title="Profile" subtitle="Public details visible on leaderboards and guild rosters.">
        <form onSubmit={handleSaveProfile} className="space-y-3">
          <input
            type="text"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Full Name"
            className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
          />
          <textarea
            rows={3}
            value={bio}
            onChange={(e) => setBio(e.target.value)}
            placeholder="Bio / Tech Stack"
            className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
          />
          <Button type="submit">Save Profile</Button>
        </form>
      </Card>

      <Card title="Change Password">
        <form onSubmit={handlePasswordChange} className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <input
            type="password"
            required
            placeholder="Current password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
          />
          <input
            type="password"
            required
            minLength={8}
            placeholder="New password (8+ chars)"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
          />
          <Button type="submit">Update Password</Button>
        </form>
      </Card>

      <Card title="Developer API Keys" subtitle="Authenticate CLI runners and CI/CD pipelines.">
        <form onSubmit={handleCreateKey} className="flex gap-2 mb-4">
          <input
            type="text"
            required
            placeholder="Key label (e.g. GitHub Actions)"
            value={keyName}
            onChange={(e) => setKeyName(e.target.value)}
            className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
          />
          <Button type="submit">
            <Key className="w-4 h-4" /> Generate Key
          </Button>
        </form>
        {newRawKey && (
          <div className="mb-4 p-3 rounded-lg bg-amber-500/10 border border-amber-500/30 text-xs font-mono text-amber-300 break-all">
            Copy now (shown once): {newRawKey}
          </div>
        )}
        <div className="space-y-2 text-sm">
          {apiKeys.map((k) => (
            <div key={k.id} className="flex items-center justify-between p-3 rounded-lg bg-slate-950 border border-slate-800">
              <div>
                <span className="font-semibold">{k.name}</span>{" "}
                <span className="font-mono text-xs text-slate-400">({k.key_prefix}...)</span>
              </div>
              <Button variant="ghost" size="sm" onClick={() => void handleRevokeKey(k.id)}>
                <Trash2 className="w-4 h-4 text-rose-400" />
              </Button>
            </div>
          ))}
        </div>
      </Card>

      <Card title="Active Sessions">
        <div className="space-y-2 text-sm">
          {sessions.map((s) => (
            <div key={s.id} className="flex items-center justify-between p-3 rounded-lg bg-slate-950 border border-slate-800">
              <div className="flex items-center gap-2">
                <UserCheck className="w-4 h-4 text-slate-400" />
                <span>{s.ip_address || "127.0.0.1"}</span>
                <Badge tone={s.is_revoked ? "rose" : "emerald"}>{s.is_revoked ? "Revoked" : "Active"}</Badge>
              </div>
              {!s.is_revoked && (
                <Button size="sm" variant="secondary" onClick={() => void handleRevokeSession(s.id)}>
                  Revoke
                </Button>
              )}
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
