import React, { useEffect, useState } from "react";
import { BookMarked, KeyRound, Plus, StickyNote } from "lucide-react";
import { apiRequest } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { useAuth } from "../context/AuthContext";

interface StudyRoom {
  id: number;
  title: string;
  topic: string;
  invite_code: string;
  max_participants: number;
}

interface StudyNote {
  id: number;
  title: string;
  content: string;
  created_at: string;
}

export function StudyRoomsPage() {
  const { user } = useAuth();
  const [rooms, setRooms] = useState<StudyRoom[]>([]);
  const [selected, setSelected] = useState<StudyRoom | null>(null);
  const [notes, setNotes] = useState<StudyNote[]>([]);
  const [title, setTitle] = useState("");
  const [topic, setTopic] = useState("");
  const [inviteCode, setInviteCode] = useState("");
  const [noteTitle, setNoteTitle] = useState("");
  const [noteContent, setNoteContent] = useState("");
  const [notice, setNotice] = useState("");

  const loadRooms = async () => {
    const data = await apiRequest<StudyRoom[]>("/study-rooms");
    setRooms(data);
  };

  useEffect(() => {
    void loadRooms().catch(() => {});
  }, []);

  const openRoom = async (room: StudyRoom) => {
    setSelected(room);
    if (user) {
      try {
        const n = await apiRequest<StudyNote[]>(`/study-rooms/${room.id}/notes`);
        setNotes(n);
      } catch {
        setNotes([]);
      }
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    const created = await apiRequest<StudyRoom>("/study-rooms", {
      method: "POST",
      body: JSON.stringify({ title, topic }),
    });
    setTitle("");
    setTopic("");
    setNotice(`Study room "${created.title}" created! Invite code: ${created.invite_code}`);
    await loadRooms();
  };

  const handleJoin = async (e: React.FormEvent) => {
    e.preventDefault();
    const joined = await apiRequest<StudyRoom>("/study-rooms/join", {
      method: "POST",
      body: JSON.stringify({ invite_code: inviteCode }),
    });
    setInviteCode("");
    setNotice(`Joined study room "${joined.title}"!`);
    await openRoom(joined);
  };

  const handleAddNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected) return;
    await apiRequest(`/study-rooms/${selected.id}/notes`, {
      method: "POST",
      body: JSON.stringify({ title: noteTitle, content: noteContent }),
    });
    setNoteTitle("");
    setNoteContent("");
    await openRoom(selected);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <BookMarked className="w-6 h-6 text-indigo-400" /> Collaborative Study Rooms
        </h1>
        <p className="text-slate-400 text-sm">Peer prep rooms with shared study notes and interview checklists.</p>
      </div>

      {notice && <Alert tone="success">{notice}</Alert>}

      {user && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <Card title="Host Study Room">
            <form onSubmit={handleCreate} className="space-y-2">
              <input
                type="text"
                required
                placeholder="Room title"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
              />
              <div className="flex gap-2">
                <input
                  type="text"
                  required
                  placeholder="Topic (e.g. System Design)"
                  value={topic}
                  onChange={(e) => setTopic(e.target.value)}
                  className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
                />
                <Button type="submit">
                  <Plus className="w-4 h-4" /> Create
                </Button>
              </div>
            </form>
          </Card>

          <Card title="Join by Invite Code">
            <form onSubmit={handleJoin} className="flex gap-2">
              <input
                type="text"
                required
                placeholder="STUDY-XXXXXX"
                value={inviteCode}
                onChange={(e) => setInviteCode(e.target.value)}
                className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm uppercase"
              />
              <Button type="submit" variant="secondary">
                <KeyRound className="w-4 h-4" /> Join
              </Button>
            </form>
          </Card>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {rooms.map((r) => (
          <Card key={r.id}>
            <div onClick={() => void openRoom(r)} className="cursor-pointer space-y-2">
              <Badge tone="indigo">{r.topic}</Badge>
              <div className="font-semibold">{r.title}</div>
              <div className="text-xs font-mono text-slate-400">Code: {r.invite_code}</div>
            </div>
          </Card>
        ))}
      </div>

      {selected && user && (
        <Card title={`${selected.title} — Shared Notes`} subtitle={selected.topic}>
          <form onSubmit={handleAddNote} className="space-y-2 mb-4">
            <input
              type="text"
              required
              placeholder="Note title"
              value={noteTitle}
              onChange={(e) => setNoteTitle(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
            />
            <textarea
              rows={3}
              required
              placeholder="Key takeaways, patterns, or code snippets..."
              value={noteContent}
              onChange={(e) => setNoteContent(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm"
            />
            <Button type="submit" size="sm">
              <StickyNote className="w-4 h-4" /> Share Note
            </Button>
          </form>
          <div className="space-y-2">
            {notes.map((n) => (
              <div key={n.id} className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                <div className="font-semibold text-sm">{n.title}</div>
                <p className="text-xs text-slate-300 mt-1 whitespace-pre-line">{n.content}</p>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
