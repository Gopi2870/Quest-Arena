import React, { useEffect, useState } from "react";
import { Bell, CheckCheck, Mail, Send, Trash2 } from "lucide-react";
import { apiRequest } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { EmptyState } from "../components/ui/EmptyState";

interface NotificationItem {
  id: number;
  category: string;
  title: string;
  message: string;
  link: string;
  is_read: boolean;
  created_at: string;
}

interface NotificationPrefs {
  email_enabled: boolean;
  xp_alerts: boolean;
  tournament_alerts: boolean;
  review_alerts: boolean;
  marketing_emails: boolean;
}

interface DirectMessageItem {
  id: number;
  sender_username: string;
  subject: string;
  body: string;
  is_read: boolean;
  created_at: string;
}

export function NotificationsPage() {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [prefs, setPrefs] = useState<NotificationPrefs | null>(null);
  const [inbox, setInbox] = useState<DirectMessageItem[]>([]);
  const [recipient, setRecipient] = useState("");
  const [msgSubject, setMsgSubject] = useState("");
  const [msgBody, setMsgBody] = useState("");
  const [notice, setNotice] = useState("");

  const load = async () => {
    const [feed, p, dms] = await Promise.all([
      apiRequest<{ unread_count: number; items: NotificationItem[] }>("/notifications"),
      apiRequest<NotificationPrefs>("/notifications/preferences"),
      apiRequest<DirectMessageItem[]>("/communications/messages/inbox").catch(() => []),
    ]);
    setItems(feed.items);
    setUnreadCount(feed.unread_count);
    setPrefs(p);
    setInbox(dms);
  };

  useEffect(() => {
    void load().catch(() => {});
  }, []);

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!recipient.trim() || !msgBody.trim()) return;
    try {
      await apiRequest("/communications/messages", {
        method: "POST",
        body: JSON.stringify({
          recipient_username: recipient.trim(),
          subject: msgSubject.trim(),
          body: msgBody.trim(),
        }),
      });
      setRecipient("");
      setMsgSubject("");
      setMsgBody("");
      setNotice("Direct message sent.");
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Could not send message.");
    }
  };

  const markRead = async (id: number) => {
    await apiRequest(`/notifications/${id}/read`, { method: "POST" });
    await load();
  };

  const markAllRead = async () => {
    await apiRequest("/notifications/read-all", { method: "POST" });
    setNotice("All notifications marked as read.");
    await load();
  };

  const clearRead = async () => {
    const res = await apiRequest<{ deleted: number }>("/notifications/clear-read", { method: "DELETE" });
    setNotice(`Cleared ${res.deleted} read notification(s).`);
    await load();
  };

  const togglePref = async (key: keyof NotificationPrefs) => {
    if (!prefs) return;
    const updated = await apiRequest<NotificationPrefs>("/notifications/preferences", {
      method: "PUT",
      body: JSON.stringify({ [key]: !prefs[key] }),
    });
    setPrefs(updated);
    setNotice("Notification preferences saved.");
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Bell className="w-6 h-6 text-indigo-400" /> Notifications
            {unreadCount > 0 && <Badge tone="rose">{unreadCount} unread</Badge>}
          </h1>
          <p className="text-slate-400 text-sm">Real-time XP alerts, tournament brackets, and review updates.</p>
        </div>
        <div className="flex items-center gap-2">
          {unreadCount > 0 && (
            <Button variant="secondary" size="sm" onClick={() => void markAllRead()}>
              <CheckCheck className="w-4 h-4" /> Mark All Read
            </Button>
          )}
          {items.some((i) => i.is_read) && (
            <Button variant="ghost" size="sm" onClick={() => void clearRead()}>
              <Trash2 className="w-4 h-4" /> Clear Read
            </Button>
          )}
        </div>
      </div>

      {notice && <Alert tone="success">{notice}</Alert>}

      {items.length === 0 ? (
        <EmptyState title="All caught up!" description="You have no notifications right now." />
      ) : (
        <div className="space-y-3">
          {items.map((n) => (
            <div
              key={n.id}
              className={`p-4 rounded-xl border flex items-start justify-between gap-4 ${
                n.is_read ? "bg-slate-900 border-slate-800" : "bg-indigo-950/30 border-indigo-500/40"
              }`}
            >
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <Badge tone="indigo">{n.category.replace("_", " ")}</Badge>
                  <span className="font-semibold text-sm">{n.title}</span>
                </div>
                <p className="text-sm text-slate-300">{n.message}</p>
              </div>
              {!n.is_read && (
                <Button size="sm" variant="ghost" onClick={() => void markRead(n.id)}>
                  Mark read
                </Button>
              )}
            </div>
          ))}
        </div>
      )}

      {prefs && (
        <Card title="Alert Preferences" subtitle="Control which events trigger notifications.">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
            {(
              [
                ["email_enabled", "Email Digest"],
                ["xp_alerts", "XP & Badge Alerts"],
                ["tournament_alerts", "Tournament Match Alerts"],
                ["review_alerts", "Design Review Alerts"],
              ] as Array<[keyof NotificationPrefs, string]>
            ).map(([key, label]) => (
              <label
                key={key}
                className="flex items-center justify-between p-3 rounded-lg bg-slate-950 border border-slate-800 cursor-pointer"
              >
                <span>{label}</span>
                <input type="checkbox" checked={prefs[key]} onChange={() => void togglePref(key)} />
              </label>
            ))}
          </div>
        </Card>
      )}

      <Card title="Direct Messages" subtitle="Send peer messages to squadmates, mentors, or organizers.">
        <form onSubmit={handleSendMessage} className="space-y-2 mb-4 text-sm">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
            <input
              type="text"
              placeholder="Recipient username"
              value={recipient}
              onChange={(e) => setRecipient(e.target.value)}
              className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700"
              required
            />
            <input
              type="text"
              placeholder="Subject"
              value={msgSubject}
              onChange={(e) => setMsgSubject(e.target.value)}
              className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700"
            />
          </div>
          <div className="flex gap-2">
            <input
              type="text"
              placeholder="Write a message..."
              value={msgBody}
              onChange={(e) => setMsgBody(e.target.value)}
              className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700"
              required
            />
            <Button type="submit" size="sm">
              <Send className="w-3.5 h-3.5" /> Send
            </Button>
          </div>
        </form>
        <div className="space-y-2 text-xs">
          {inbox.map((m) => (
            <div key={m.id} className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex items-start justify-between gap-2">
              <div>
                <div className="font-semibold flex items-center gap-1.5">
                  <Mail className="w-3.5 h-3.5 text-indigo-400" /> @{m.sender_username} — {m.subject || "Direct Message"}
                </div>
                <p className="text-slate-300 mt-1">{m.body}</p>
              </div>
              <Badge tone={m.is_read ? "slate" : "indigo"}>{m.is_read ? "Read" : "New"}</Badge>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
