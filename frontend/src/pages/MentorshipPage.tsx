import React, { useEffect, useState } from "react";
import { Handshake, CheckCircle2, UserPlus } from "lucide-react";
import { apiRequest } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { useAuth } from "../context/AuthContext";

interface Mentor {
  id: number;
  user_id: number;
  username: string;
  level: number;
  headline: string;
  specialties: string[];
  sessions_completed: number;
}

interface SessionItem {
  id: number;
  mentor_user_id: number;
  mentee_user_id: number;
  topic: string;
  status: string;
  xp_bounty: number;
}

export function MentorshipPage() {
  const { user } = useAuth();
  const [mentors, setMentors] = useState<Mentor[]>([]);
  const [sessions, setSessions] = useState<SessionItem[]>([]);
  const [headline, setHeadline] = useState("");
  const [topic, setTopic] = useState("");
  const [notice, setNotice] = useState("");

  const load = async () => {
    const m = await apiRequest<Mentor[]>("/mentorship/mentors");
    setMentors(m);
    if (user) {
      const s = await apiRequest<SessionItem[]>("/mentorship/sessions/my");
      setSessions(s);
    }
  };

  useEffect(() => {
    void load().catch(() => {});
  }, [user]);

  const handleBecomeMentor = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/mentorship/become-mentor", {
      method: "POST",
      body: JSON.stringify({ headline, specialties: ["coding", "architecture"] }),
    });
    setHeadline("");
    setNotice("You are now listed as a QuestArena Peer Mentor!");
    await load();
  };

  const handleRequestSession = async (mentorUserId: number) => {
    if (!topic.trim()) {
      setNotice("Enter a session topic first.");
      return;
    }
    await apiRequest("/mentorship/sessions", {
      method: "POST",
      body: JSON.stringify({ mentor_user_id: mentorUserId, topic }),
    });
    setTopic("");
    setNotice("Mentorship session requested!");
    await load();
  };

  const handleComplete = async (id: number) => {
    await apiRequest(`/mentorship/sessions/${id}/complete`, { method: "POST" });
    setNotice("Session marked complete — XP bounty awarded to mentor!");
    await load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Handshake className="w-6 h-6 text-indigo-400" /> Peer Mentorship
        </h1>
        <p className="text-slate-400 text-sm">Connect with experienced competitors for 1-on-1 code & design reviews.</p>
      </div>

      {notice && <Alert tone="success">{notice}</Alert>}

      {user && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <Card title="Become a Mentor">
            <form onSubmit={handleBecomeMentor} className="flex gap-2">
              <input
                type="text"
                required
                minLength={5}
                placeholder="Your expertise headline..."
                value={headline}
                onChange={(e) => setHeadline(e.target.value)}
                className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
              />
              <Button type="submit">
                <UserPlus className="w-4 h-4" /> Register
              </Button>
            </form>
          </Card>

          <Card title="Session Topic">
            <input
              type="text"
              placeholder="Topic for your next mentorship request..."
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
            />
          </Card>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {mentors.map((m) => (
          <Card key={m.id}>
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-bold">@{m.username}</span>
                <Badge tone="indigo">Lvl {m.level}</Badge>
              </div>
              <p className="text-sm text-slate-300">{m.headline}</p>
              <div className="text-xs text-slate-400">{m.sessions_completed} sessions completed</div>
              {user && user.id !== m.user_id && (
                <Button size="sm" onClick={() => void handleRequestSession(m.user_id)}>
                  Request Session
                </Button>
              )}
            </div>
          </Card>
        ))}
      </div>

      {sessions.length > 0 && (
        <Card title="My Mentorship Sessions">
          <div className="space-y-2 text-sm">
            {sessions.map((s) => (
              <div key={s.id} className="flex items-center justify-between p-3 rounded-lg bg-slate-950 border border-slate-800">
                <div>
                  <span className="font-semibold">{s.topic}</span>{" "}
                  <Badge tone={s.status === "completed" ? "emerald" : "amber"}>{s.status}</Badge>
                </div>
                {s.status !== "completed" && (
                  <Button size="sm" variant="secondary" onClick={() => void handleComplete(s.id)}>
                    <CheckCircle2 className="w-3.5 h-3.5" /> Complete
                  </Button>
                )}
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
