import React, { useEffect, useState } from "react";
import { Webhook, Trash2, Send } from "lucide-react";
import { apiRequest } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";

interface WebhookItem {
  id: number;
  url: string;
  events: string[];
  is_active: boolean;
}

export function DeveloperPortalPage() {
  const [hooks, setHooks] = useState<WebhookItem[]>([]);
  const [url, setUrl] = useState("");
  const [newSecret, setNewSecret] = useState("");
  const [notice, setNotice] = useState("");

  const load = async () => {
    const data = await apiRequest<WebhookItem[]>("/webhooks");
    setHooks(data);
  };

  useEffect(() => {
    void load().catch(() => {});
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiRequest<WebhookItem & { secret: string }>("/webhooks", {
      method: "POST",
      body: JSON.stringify({ url, events: ["submission.graded", "xp.awarded"] }),
    });
    setNewSecret(res.secret);
    setUrl("");
    await load();
  };

  const handlePing = async (id: number) => {
    const res = await apiRequest<{ status_code: number }>(`/webhooks/${id}/test`, { method: "POST" });
    setNotice(`Test webhook delivered (HTTP ${res.status_code}).`);
  };

  const handleRotateSecret = async (id: number) => {
    const res = await apiRequest<WebhookItem & { secret: string }>(`/webhooks/${id}/rotate-secret`, {
      method: "POST",
    });
    setNewSecret(res.secret);
    setNotice("Webhook signing secret rotated.");
  };

  const handleToggle = async (id: number) => {
    const res = await apiRequest<WebhookItem>(`/webhooks/${id}/toggle`, { method: "POST" });
    setNotice(`Webhook ${res.is_active ? "resumed" : "paused"}.`);
    await load();
  };

  const handleDelete = async (id: number) => {
    await apiRequest(`/webhooks/${id}`, { method: "DELETE" });
    await load();
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Webhook className="w-6 h-6 text-indigo-400" /> Developer Webhooks
        </h1>
        <p className="text-slate-400 text-sm">Subscribe to HMAC-SHA256 signed QuestArena events.</p>
      </div>

      {notice && <Alert tone="success">{notice}</Alert>}

      <Card title="Register Webhook Endpoint">
        <form onSubmit={handleCreate} className="flex gap-2">
          <input
            type="url"
            required
            placeholder="https://api.yourapp.com/webhooks/questarena"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
          />
          <Button type="submit">Add Endpoint</Button>
        </form>
        {newSecret && (
          <div className="mt-3 p-3 rounded-lg bg-amber-500/10 border border-amber-500/30 text-xs font-mono text-amber-300">
            Signing Secret (shown once): {newSecret}
          </div>
        )}
      </Card>

      <div className="space-y-3">
        {hooks.map((h) => (
          <Card key={h.id}>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="font-mono text-sm">{h.url}</div>
                <div className="flex gap-1.5 mt-1">
                  {h.events.map((ev) => (
                    <Badge key={ev} tone="indigo">{ev}</Badge>
                  ))}
                </div>
              </div>
              <div className="flex gap-2">
                <Button size="sm" variant="secondary" onClick={() => void handlePing(h.id)}>
                  <Send className="w-3.5 h-3.5" /> Test Ping
                </Button>
                <Button size="sm" variant="secondary" onClick={() => void handleRotateSecret(h.id)}>
                  Rotate Secret
                </Button>
                <Button size="sm" variant="secondary" onClick={() => void handleToggle(h.id)}>
                  {h.is_active ? "Pause" : "Resume"}
                </Button>
                <Button size="sm" variant="ghost" onClick={() => void handleDelete(h.id)}>
                  <Trash2 className="w-4 h-4 text-rose-400" />
                </Button>
              </div>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
