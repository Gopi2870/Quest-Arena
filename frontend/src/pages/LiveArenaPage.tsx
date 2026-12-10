import { useEffect, useRef, useState } from "react";
import { Flame, Play, Radio, Send, Swords, Trophy, Zap } from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";

interface RoomPlayer {
  username: string;
  score: number;
  combo: number;
  answered: number;
}

interface BlitzQuestion {
  id: string;
  prompt: string;
  options: string[];
}

interface ArenaRoom {
  code: string;
  title: string;
  status: "waiting" | "live" | "finished";
  player_count: number;
  leaderboard: RoomPlayer[];
  current_question: BlitzQuestion;
}

const WS_BASE = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1").replace(/^http/, "ws");

export function LiveArenaPage() {
  const { user } = useAuth();
  const [rooms, setRooms] = useState<ArenaRoom[]>([]);
  const [activeRoom, setActiveRoom] = useState<ArenaRoom | null>(null);
  const [feed, setFeed] = useState<string[]>([]);
  const [timeLeft, setTimeLeft] = useState(60);
  const [taunt, setTaunt] = useState("");
  const [guestName, setGuestName] = useState(() => `Challenger-${Math.floor(100 + Math.random() * 900)}`);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  const playerName = user?.username || guestName;

  useEffect(() => {
    void apiRequest<ArenaRoom[]>("/arena/rooms").then(setRooms).catch(() => {});
    return () => {
      wsRef.current?.close();
    };
  }, []);

  useEffect(() => {
    if (!activeRoom || activeRoom.status !== "live") return;
    const timer = setInterval(() => {
      setTimeLeft((prev) => {
        if (prev <= 1) {
          wsRef.current?.send(JSON.stringify({ action: "finish_match" }));
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [activeRoom?.status]);

  const joinRoom = (code: string) => {
    wsRef.current?.close();
    setFeed([]);
    void apiRequest<Array<{ event_type: string; actor_username: string }>>(`/arena/rooms/${code}/events?limit=8`)
      .then((evs) => {
        if (evs.length > 0) {
          setFeed(evs.map((e) => `[${e.event_type}] ${e.actor_username}`));
        }
      })
      .catch(() => {});
    const ws = new WebSocket(`${WS_BASE}/ws/arena/${code}?username=${encodeURIComponent(playerName)}`);
    wsRef.current = ws;

    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    ws.onmessage = (evt) => {
      const msg = JSON.parse(evt.data);
      if (msg.room) setActiveRoom(msg.room);
      if (msg.type === "match_started") setTimeLeft(60);
      if (msg.event) setFeed((prev) => [msg.event, ...prev].slice(0, 12));
    };
  };

  const requestRematch = async () => {
    if (!activeRoom || !user) return;
    const res = await apiRequest<{ room: ArenaRoom }>(`/arena/rooms/${activeRoom.code}/rematch`, {
      method: "POST",
    });
    setActiveRoom(res.room);
    setTimeLeft(60);
  };

  const forfeitMatch = async () => {
    if (!activeRoom || !user) return;
    const res = await apiRequest<{ room: ArenaRoom }>(`/arena/rooms/${activeRoom.code}/forfeit`, {
      method: "POST",
    });
    setActiveRoom(res.room);
  };

  const createAndJoinRoom = async () => {
    const created = await apiRequest<ArenaRoom>("/arena/rooms", {
      method: "POST",
      body: JSON.stringify({ title: `${playerName}'s Blitz Arena` }),
    });
    setRooms((prev) => [created, ...prev]);
    joinRoom(created.code);
  };

  const startMatch = () => {
    setTimeLeft(60);
    wsRef.current?.send(JSON.stringify({ action: "start_match" }));
  };

  const submitAnswer = (option: string) => {
    wsRef.current?.send(JSON.stringify({ action: "submit_answer", answer: option }));
  };

  const sendTaunt = (text: string) => {
    if (!text.trim()) return;
    wsRef.current?.send(JSON.stringify({ action: "taunt", text }));
    setTaunt("");
  };

  const myState = activeRoom?.leaderboard.find((p) => p.username === playerName);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold flex items-center gap-2 tracking-tight">
            <Swords className="w-6 h-6 text-rose-400" /> Live Multiplayer Arena
            <span className="text-xs px-2 py-0.5 rounded-full bg-rose-500/20 text-rose-300 border border-rose-500/40 flex items-center gap-1">
              <Radio className="w-3 h-3 animate-pulse" /> REAL-TIME
            </span>
          </h1>
          <p className="text-slate-400 text-sm">
            Compete head-to-head over WebSockets. Build combo streaks up to 3x!
          </p>
        </div>

        <div className="flex items-center gap-2">
          {!user && (
            <input
              type="text"
              value={guestName}
              onChange={(e) => setGuestName(e.target.value)}
              className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-sm"
              placeholder="Callsign"
            />
          )}
          <button
            onClick={() => void createAndJoinRoom()}
            className="px-4 py-2 rounded-lg bg-rose-600 hover:bg-rose-500 text-sm font-bold"
          >
            + Host New Match
          </button>
        </div>
      </div>

      {!activeRoom ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {rooms.map((r) => (
            <div
              key={r.code}
              className="bg-slate-900 border border-slate-800 hover:border-rose-500/50 rounded-2xl p-6 flex items-center justify-between transition"
            >
              <div>
                <div className="text-xs font-mono text-rose-400">{r.code}</div>
                <h2 className="text-lg font-bold mt-1">{r.title}</h2>
                <div className="text-xs text-slate-400 mt-1">
                  {r.player_count} online • Status: <span className="uppercase">{r.status}</span>
                </div>
              </div>
              <button
                onClick={() => joinRoom(r.code)}
                className="px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 font-bold text-sm"
              >
                Enter Arena
              </button>
            </div>
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-4">
            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
              <div>
                <div className="text-xs font-mono text-rose-400">
                  ROOM {activeRoom.code} • {connected ? "CONNECTED" : "RECONNECTING"}
                </div>
                <div className="text-xl font-bold">{activeRoom.title}</div>
              </div>
              <div className="flex items-center gap-4">
                <div className="text-center px-3 py-1.5 rounded-xl bg-slate-950 border border-slate-800">
                  <div className="text-[10px] text-slate-400 uppercase">Timer</div>
                  <div className="text-lg font-mono font-bold text-sky-400">{timeLeft}s</div>
                </div>
                <div className="text-center px-3 py-1.5 rounded-xl bg-slate-950 border border-amber-500/30">
                  <div className="text-[10px] text-slate-400 uppercase">Combo</div>
                  <div className="text-lg font-bold text-amber-400 flex items-center gap-1">
                    <Flame className="w-4 h-4" /> {Math.min(3, Math.max(1, myState?.combo || 1))}x
                  </div>
                </div>
                <button
                  onClick={startMatch}
                  className="flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 font-bold text-sm"
                >
                  <Play className="w-4 h-4" /> {activeRoom.status === "live" ? "Restart" : "Start Match"}
                </button>
                {user && (
                  <>
                    <button
                      onClick={() => void requestRematch()}
                      className="px-3 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 font-semibold text-xs"
                    >
                      Rematch
                    </button>
                    <button
                      onClick={() => void forfeitMatch()}
                      className="px-3 py-2.5 rounded-xl bg-slate-800 hover:bg-rose-900/60 border border-slate-700 font-semibold text-xs"
                    >
                      Forfeit
                    </button>
                  </>
                )}
              </div>
            </div>

            {activeRoom.status === "finished" ? (
              <div className="bg-gradient-to-br from-amber-950/40 to-slate-900 border border-amber-500/40 rounded-2xl p-8 text-center space-y-3">
                <Trophy className="w-12 h-12 text-amber-400 mx-auto" />
                <h2 className="text-2xl font-extrabold">Match Complete!</h2>
                <p className="text-slate-300">
                  Winner:{" "}
                  <span className="font-bold text-amber-300">
                    {activeRoom.leaderboard[0]?.username || "N/A"} ({activeRoom.leaderboard[0]?.score || 0} pts)
                  </span>
                </p>
              </div>
            ) : (
              <div className="bg-slate-900 border border-indigo-500/40 rounded-2xl p-6 space-y-4">
                <div className="flex items-center justify-between text-xs text-indigo-300 uppercase tracking-wider">
                  <span className="flex items-center gap-1">
                    <Zap className="w-4 h-4 text-amber-400" /> Rapid-Fire Question
                  </span>
                  <span>+100 × Combo pts</span>
                </div>
                <h3 className="text-xl font-bold">{activeRoom.current_question.prompt}</h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {activeRoom.current_question.options.map((opt) => (
                    <button
                      key={opt}
                      onClick={() => submitAnswer(opt)}
                      className="p-4 text-left rounded-xl bg-slate-950 border border-slate-700 hover:border-indigo-400 hover:bg-indigo-950/30 font-medium transition active:scale-[0.98]"
                    >
                      {opt}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="space-y-4">
            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5">
              <h3 className="font-bold text-sm uppercase tracking-wider text-slate-400 mb-3">Live Standings</h3>
              <div className="space-y-2">
                {activeRoom.leaderboard.map((p, i) => (
                  <div
                    key={p.username}
                    className={`flex items-center justify-between p-2.5 rounded-lg text-sm ${
                      p.username === playerName ? "bg-indigo-600/20 border border-indigo-500/40" : "bg-slate-950"
                    }`}
                  >
                    <span className="font-semibold">
                      #{i + 1} {p.username}
                    </span>
                    <span className="font-mono font-bold text-amber-400">{p.score}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-3">
              <h3 className="font-bold text-sm uppercase tracking-wider text-slate-400">Battle Feed</h3>
              <div className="space-y-1.5 max-h-48 overflow-y-auto text-xs">
                {feed.map((item, idx) => (
                  <div key={idx} className="p-2 rounded bg-slate-950 text-slate-300">
                    {item}
                  </div>
                ))}
              </div>
              <div className="flex gap-1.5">
                {["GG!", "Combo!", "Too fast!"].map((quick) => (
                  <button
                    key={quick}
                    onClick={() => sendTaunt(quick)}
                    className="text-xs px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700"
                  >
                    {quick}
                  </button>
                ))}
              </div>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={taunt}
                  onChange={(e) => setTaunt(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && sendTaunt(taunt)}
                  placeholder="Send battle chat..."
                  className="flex-1 px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-xs"
                />
                <button
                  onClick={() => sendTaunt(taunt)}
                  className="p-2 rounded-lg bg-indigo-600 hover:bg-indigo-500"
                >
                  <Send className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
