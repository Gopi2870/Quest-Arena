import { useEffect, useState } from "react";
import { Bell, CheckCheck } from "lucide-react";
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

export function NotificationsPage() {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [prefs, setPrefs] = useState<NotificationPrefs | null>(null);
  const [notice, setNotice] = useState("");

  const load = async () => {
    const [feed, p] = await Promise.all([
      apiRequest<{ unread_count: number; items: NotificationItem[] }>("/notifications"),
      apiRequest<NotificationPrefs>("/notifications/preferences"),
    ]);
    setItems(feed.items);
    setUnreadCount(feed.unread_count);
    setPrefs(p);
  };

  useEffect(() => {
    void load().catch(() => {});
  }, []);

  const markRead = async (id: number) => {
    await apiRequest(`/notifications/${id}/read`, { method: "POST" });
    await load();
  };

  const markAllRead = async () => {
    await apiRequest("/notifications/read-all", { method: "POST" });
    setNotice("All notifications marked as read.");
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
        {unreadCount > 0 && (
          <Button variant="secondary" size="sm" onClick={() => void markAllRead()}>
            <CheckCheck className="w-4 h-4" /> Mark All Read
          </Button>
        )}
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
    </div>
  );
}
