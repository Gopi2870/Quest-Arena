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

interface LoginHistoryItem {
  id: number;
  email: string;
  ip_address: string;
  user_agent: string;
  status: string;
  created_at: string;
}

interface MFASetupPayload {
  secret: string;
  otpauth_uri: string;
  backup_codes: string[];
}

export function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [bio, setBio] = useState(user?.bio || "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [sessions, setSessions] = useState<SessionItem[]>([]);
  const [apiKeys, setApiKeys] = useState<APIKeyItem[]>([]);
  const [loginHistory, setLoginHistory] = useState<LoginHistoryItem[]>([]);
  const [mfaEnabled, setMfaEnabled] = useState(false);
  const [mfaSetupData, setMfaSetupData] = useState<MFASetupPayload | null>(null);
  const [mfaCode, setMfaCode] = useState("");
  const [mfaDisablePassword, setMfaDisablePassword] = useState("");
  const [verifyTokenInput, setVerifyTokenInput] = useState("");
  const [keyName, setKeyName] = useState("");
  const [newRawKey, setNewRawKey] = useState("");
  const [checklist, setChecklist] = useState<{ score: number; recommendations: string[] } | null>(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  const loadSecurity = async () => {
    const [s, k, h, mfa, chk] = await Promise.all([
      apiRequest<SessionItem[]>("/users/me/sessions"),
      apiRequest<APIKeyItem[]>("/users/me/api-keys"),
      apiRequest<LoginHistoryItem[]>("/auth/login-history"),
      apiRequest<{ is_enabled: boolean }>("/auth/mfa/status"),
      apiRequest<{ score: number; recommendations: string[] }>("/security/v2/my-checklist").catch(() => null),
    ]);
    setSessions(s);
    setApiKeys(k);
    setLoginHistory(h);
    setMfaEnabled(mfa.is_enabled);
    setChecklist(chk);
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

  const handleRequestEmailVerify = async () => {
    setError("");
    const res = await apiRequest<{ already_verified: boolean; verification_token?: string }>(
      "/auth/verify-email/request",
      { method: "POST" }
    );
    if (res.verification_token) {
      setVerifyTokenInput(res.verification_token);
      setNotice("Verification token issued (pre-filled for local verification).");
    } else {
      setNotice("Verification email requested.");
    }
  };

  const handleConfirmEmailVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiRequest("/auth/verify-email/confirm", {
        method: "POST",
        body: JSON.stringify({ token: verifyTokenInput }),
      });
      await refreshUser();
      setVerifyTokenInput("");
      setNotice("Email address verified.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Email verification failed");
    }
  };

  const handleSetupMfa = async () => {
    setError("");
    const res = await apiRequest<MFASetupPayload>("/auth/mfa/setup", { method: "POST" });
    setMfaSetupData(res);
  };

  const handleEnableMfa = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiRequest("/auth/mfa/enable", {
        method: "POST",
        body: JSON.stringify({ code: mfaCode }),
      });
      setMfaSetupData(null);
      setMfaCode("");
      await loadSecurity();
      setNotice("Two-factor authentication enabled.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to enable MFA");
    }
  };

  const handleDisableMfa = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiRequest("/auth/mfa/disable", {
        method: "POST",
        body: JSON.stringify({ password: mfaDisablePassword }),
      });
      setMfaDisablePassword("");
      await loadSecurity();
      setNotice("Two-factor authentication disabled.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to disable MFA");
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Shield className="w-6 h-6 text-indigo-400" /> Account & Security Settings
          </h1>
          <p className="text-slate-400 text-sm">Manage your profile, password, active sessions, and developer API keys.</p>
        </div>
        {checklist && (
          <Badge tone={checklist.score >= 90 ? "emerald" : "amber"}>
            Security Score: {checklist.score}/100
          </Badge>
        )}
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

      <Card title="Email Verification & MFA" subtitle="Verify your email and protect your account with TOTP MFA.">
        <div className="space-y-4 text-sm">
          <div className="flex items-center justify-between">
            <span>Email Status: <Badge tone="indigo">{user?.email || "Account"}</Badge></span>
            <Button size="sm" variant="secondary" onClick={() => void handleRequestEmailVerify()}>
              Request Verification Token
            </Button>
          </div>
          <form onSubmit={handleConfirmEmailVerify} className="flex gap-2">
            <input
              type="text"
              value={verifyTokenInput}
              onChange={(e) => setVerifyTokenInput(e.target.value)}
              placeholder="Paste verification token"
              className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
            />
            <Button type="submit" size="sm">Verify Email</Button>
          </form>

          <div className="pt-3 border-t border-slate-800 space-y-3">
            <div className="flex items-center justify-between">
              <span>Two-Factor Authentication (MFA)</span>
              <Badge tone={mfaEnabled ? "emerald" : "rose"}>{mfaEnabled ? "Enabled" : "Disabled"}</Badge>
            </div>
            {!mfaEnabled ? (
              <div className="space-y-3">
                <Button size="sm" variant="secondary" onClick={() => void handleSetupMfa()}>
                  Initialize MFA Secret
                </Button>
                {mfaSetupData && (
                  <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 space-y-2">
                    <div className="text-xs text-slate-400">Secret: <code className="text-amber-300">{mfaSetupData.secret}</code></div>
                    <div className="text-xs text-slate-400">Backup Codes: {mfaSetupData.backup_codes.join(", ")}</div>
                    <form onSubmit={handleEnableMfa} className="flex gap-2">
                      <input
                        type="text"
                        value={mfaCode}
                        onChange={(e) => setMfaCode(e.target.value)}
                        placeholder="6-digit TOTP or backup code"
                        className="flex-1 px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm"
                      />
                      <Button type="submit" size="sm">Confirm & Enable</Button>
                    </form>
                  </div>
                )}
              </div>
            ) : (
              <form onSubmit={handleDisableMfa} className="flex gap-2">
                <input
                  type="password"
                  value={mfaDisablePassword}
                  onChange={(e) => setMfaDisablePassword(e.target.value)}
                  placeholder="Enter password to disable MFA"
                  className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
                />
                <Button type="submit" size="sm" variant="secondary">Disable MFA</Button>
              </form>
            )}
          </div>
        </div>
      </Card>

      <Card title="Recent Login History">
        <div className="space-y-2 text-xs">
          {loginHistory.map((item) => (
            <div key={item.id} className="flex items-center justify-between p-2.5 rounded-lg bg-slate-950 border border-slate-800">
              <span>{item.ip_address || "127.0.0.1"} • {item.email}</span>
              <div className="flex items-center gap-2">
                <Badge tone={item.status === "success" ? "emerald" : "rose"}>{item.status}</Badge>
                <span className="text-slate-500">{new Date(item.created_at).toLocaleString()}</span>
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
