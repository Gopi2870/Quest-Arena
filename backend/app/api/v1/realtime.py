import asyncio
import json
import random
from dataclasses import dataclass, field
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from pydantic import BaseModel
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.arena_telemetry_pr21 import ArenaMatchEvent
from app.models.user import User
from app.services.seed_service import ensure_seed_data

router = APIRouter(tags=["Real-Time Arena"])

BLITZ_QUESTIONS = [
    {"id": "b1", "prompt": "What is the time complexity of Binary Search?", "options": ["O(n)", "O(log n)", "O(n log n)", "O(1)"], "answer": "O(log n)"},
    {"id": "b2", "prompt": "Which port does HTTPS use by default?", "options": ["80", "22", "443", "8080"], "answer": "443"},
    {"id": "b3", "prompt": "In Python, which keyword defines a generator?", "options": ["yield", "async", "emit", "return"], "answer": "yield"},
    {"id": "b4", "prompt": "Which SQL clause filters grouped rows?", "options": ["WHERE", "HAVING", "ORDER BY", "LIMIT"], "answer": "HAVING"},
    {"id": "b5", "prompt": "2^10 equals what value?", "options": ["512", "1000", "1024", "2048"], "answer": "1024"},
    {"id": "b6", "prompt": "Which HTTP method is idempotent for full replacement?", "options": ["POST", "PUT", "PATCH", "CONNECT"], "answer": "PUT"},
]


@dataclass
class PlayerState:
    username: str
    score: int = 0
    combo: int = 0
    answered: int = 0


@dataclass
class ArenaRoom:
    code: str
    title: str
    status: str = "waiting"  # waiting | live | finished
    players: dict[str, PlayerState] = field(default_factory=dict)
    connections: list[WebSocket] = field(default_factory=list)
    question_index: int = 0
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())

    def snapshot(self) -> dict:
        leaderboard = sorted(
            [
                {"username": p.username, "score": p.score, "combo": p.combo, "answered": p.answered}
                for p in self.players.values()
            ],
            key=lambda x: x["score"],
            reverse=True,
        )
        return {
            "code": self.code,
            "title": self.title,
            "status": self.status,
            "player_count": len(self.players),
            "leaderboard": leaderboard,
            "current_question": BLITZ_QUESTIONS[self.question_index % len(BLITZ_QUESTIONS)],
        }


class ArenaManager:
    def __init__(self):
        self.rooms: dict[str, ArenaRoom] = {
            "BLITZ-1": ArenaRoom(code="BLITZ-1", title="Lightning Code & Tech Blitz"),
            "GAUNTLET-2": ArenaRoom(code="GAUNTLET-2", title="Speed Logic Gauntlet"),
        }

    def get_or_create(self, code: str, title: str | None = None) -> ArenaRoom:
        norm = code.strip().upper()
        if norm not in self.rooms:
            self.rooms[norm] = ArenaRoom(code=norm, title=title or f"Arena {norm}")
        return self.rooms[norm]

    async def broadcast(self, room: ArenaRoom, event: dict):
        dead: list[WebSocket] = []
        payload = json.dumps(event)
        for ws in list(room.connections):
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            if ws in room.connections:
                room.connections.remove(ws)


arena_manager = ArenaManager()


class CreateRoomRequest(BaseModel):
    title: str = "Custom Live Arena"


def _record_room_event(
    db: Session,
    room_code: str,
    event_type: str,
    actor_username: str,
    payload: dict | None = None,
) -> ArenaMatchEvent:
    ev = ArenaMatchEvent(
        room_code=room_code.strip().upper(),
        event_type=event_type,
        actor_username=actor_username,
        payload_json=payload or {},
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return ev


@router.get("/arena/rooms")
def list_arena_rooms(
    status_filter: str | None = Query(default=None),
    q: str = Query(default=""),
):
    rooms = list(arena_manager.rooms.values())
    if status_filter:
        rooms = [r for r in rooms if r.status == status_filter.strip().lower()]
    if q.strip():
        needle = q.strip().lower()
        rooms = [r for r in rooms if needle in r.title.lower() or needle in r.code.lower()]
    return [r.snapshot() for r in rooms]


@router.get("/arena/stats")
def get_arena_stats(db: Session = Depends(get_db)):
    rooms = list(arena_manager.rooms.values())
    total_events = int(db.scalar(select(func.count(ArenaMatchEvent.id))) or 0)
    return {
        "total_rooms": len(rooms),
        "live_rooms": sum(1 for r in rooms if r.status == "live"),
        "waiting_rooms": sum(1 for r in rooms if r.status == "waiting"),
        "finished_rooms": sum(1 for r in rooms if r.status == "finished"),
        "total_active_players": sum(len(r.players) for r in rooms),
        "total_recorded_events": total_events,
    }


@router.get("/arena/rooms/{room_code}/summary")
def get_arena_room_summary(room_code: str, db: Session = Depends(get_db)):
    norm = room_code.strip().upper()
    room = arena_manager.rooms.get(norm)
    if not room:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Arena room not found")
    events_count = int(
        db.scalar(select(func.count(ArenaMatchEvent.id)).where(ArenaMatchEvent.room_code == norm)) or 0
    )
    return {
        "code": room.code,
        "title": room.title,
        "status": room.status,
        "player_count": len(room.players),
        "total_events": events_count,
        "created_at": room.created_at,
    }


@router.post("/arena/rooms")
def create_arena_room(payload: CreateRoomRequest, db: Session = Depends(get_db)):
    code = f"ARENA-{random.randint(100, 999)}"
    room = arena_manager.get_or_create(code, payload.title)
    _record_room_event(db, room.code, "arena.room_created", "system", {"title": room.title})
    return room.snapshot()


@router.get("/arena/rooms/{room_code}/events")
def list_room_events(
    room_code: str,
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
):
    norm = room_code.strip().upper()
    rows = db.scalars(
        select(ArenaMatchEvent)
        .where(ArenaMatchEvent.room_code == norm)
        .order_by(desc(ArenaMatchEvent.id))
        .limit(limit)
    ).all()
    return [
        {
            "id": ev.id,
            "room_code": ev.room_code,
            "event_type": ev.event_type,
            "actor_username": ev.actor_username,
            "payload": ev.payload_json,
            "created_at": ev.created_at.isoformat(),
        }
        for ev in rows
    ]


@router.post("/arena/rooms/{room_code}/forfeit")
async def forfeit_arena_room(
    room_code: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    norm = room_code.strip().upper()
    room = arena_manager.rooms.get(norm)
    if not room:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Arena room not found")
    room.players.pop(current_user.username, None)
    if len(room.players) <= 1 and room.status == "live":
        room.status = "finished"
    _record_room_event(db, norm, "arena.forfeit", current_user.username, {"status": room.status})
    await arena_manager.broadcast(
        room,
        {
            "type": "room_state",
            "event": f"{current_user.username} forfeited the match.",
            "room": room.snapshot(),
        },
    )
    return {"status": "forfeited", "room": room.snapshot()}


@router.post("/arena/rooms/{room_code}/rematch")
async def rematch_arena_room(
    room_code: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    norm = room_code.strip().upper()
    room = arena_manager.rooms.get(norm)
    if not room:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Arena room not found")
    room.status = "waiting"
    room.question_index = 0
    for p in room.players.values():
        p.score = 0
        p.combo = 0
        p.answered = 0
    _record_room_event(db, norm, "arena.rematch", current_user.username, {"player_count": len(room.players)})
    await arena_manager.broadcast(
        room,
        {
            "type": "room_state",
            "event": f"{current_user.username} initiated a rematch!",
            "room": room.snapshot(),
        },
    )
    return {"status": "reset", "room": room.snapshot()}


@router.post("/arena/seed")
def seed_arena_quests(db: Session = Depends(get_db)):
    created = ensure_seed_data(db)
    return {"seeded_challenges": created}


@router.websocket("/ws/arena/{room_code}")
async def arena_websocket(websocket: WebSocket, room_code: str, username: str = "Player"):
    await websocket.accept()
    room = arena_manager.get_or_create(room_code)
    room.connections.append(websocket)
    player_name = username.strip() or f"Player-{random.randint(10, 99)}"
    if player_name not in room.players:
        room.players[player_name] = PlayerState(username=player_name)

    await arena_manager.broadcast(
        room,
        {
            "type": "room_state",
            "event": f"{player_name} entered the arena!",
            "room": room.snapshot(),
        },
    )

    try:
        while True:
            raw = await websocket.receive_text()
            msg = json.loads(raw)
            action = msg.get("action")

            if action == "start_match":
                room.status = "live"
                room.question_index = 0
                for p in room.players.values():
                    p.score = 0
                    p.combo = 0
                    p.answered = 0
                await arena_manager.broadcast(
                    room,
                    {
                        "type": "match_started",
                        "event": f"{player_name} started the live match!",
                        "room": room.snapshot(),
                    },
                )

            elif action == "submit_answer":
                room.status = "live"
                q = BLITZ_QUESTIONS[room.question_index % len(BLITZ_QUESTIONS)]
                given = str(msg.get("answer", ""))
                p = room.players[player_name]
                p.answered += 1
                if given == q["answer"]:
                    p.combo += 1
                    points = 100 * min(3, p.combo)
                    p.score += points
                    event_text = f"{player_name} scored +{points} pts ({p.combo}x COMBO!)"
                else:
                    p.combo = 0
                    event_text = f"{player_name} missed! Combo reset."

                room.question_index += 1
                await arena_manager.broadcast(
                    room,
                    {
                        "type": "score_update",
                        "event": event_text,
                        "correct": given == q["answer"],
                        "room": room.snapshot(),
                    },
                )

            elif action == "finish_match":
                room.status = "finished"
                await arena_manager.broadcast(
                    room,
                    {
                        "type": "match_finished",
                        "event": "Match finished! Check final standings.",
                        "room": room.snapshot(),
                    },
                )

            elif action == "taunt":
                text = str(msg.get("text", "GLHF!"))[:80]
                await arena_manager.broadcast(
                    room,
                    {
                        "type": "chat",
                        "event": f"{player_name}: {text}",
                        "room": room.snapshot(),
                    },
                )
            await asyncio.sleep(0)
    except WebSocketDisconnect:
        if websocket in room.connections:
            room.connections.remove(websocket)
        room.players.pop(player_name, None)
        await arena_manager.broadcast(
            room,
            {
                "type": "room_state",
                "event": f"{player_name} left the arena.",
                "room": room.snapshot(),
            },
        )
