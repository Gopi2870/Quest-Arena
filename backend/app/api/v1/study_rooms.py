import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.study_room import StudyRoom, StudyRoomNote, StudyRoomParticipant
from app.models.study_room_tasks_pr26 import StudyRoomTask, StudyRoomTimer
from app.models.user import User

router = APIRouter(prefix="/study-rooms", tags=["Collaborative Study Rooms"])


class StudyRoomCreate(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    topic: str = Field(min_length=2, max_length=100)
    max_participants: int = Field(default=20, ge=2, le=100)


class StudyRoomJoinRequest(BaseModel):
    invite_code: str


class StudyRoomOut(BaseModel):
    id: int
    title: str
    topic: str
    invite_code: str
    host_id: int
    max_participants: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class StudyNoteCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    content: str = Field(min_length=2, max_length=5000)


class StudyNoteOut(BaseModel):
    id: int
    room_id: int
    author_id: int
    title: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class StudyTaskCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)


class StudyTaskOut(BaseModel):
    id: int
    room_id: int
    author_id: int
    title: str
    completed: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class StudyTimerSet(BaseModel):
    phase: str = Field(default="focus", pattern="^(focus|break)$")
    duration_minutes: int = Field(default=25, ge=1, le=120)


def _require_room_member(db: Session, room_id: int, user_id: int) -> StudyRoom:
    room = db.get(StudyRoom, room_id)
    if not room:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study room not found")
    member = db.scalar(
        select(StudyRoomParticipant).where(
            StudyRoomParticipant.room_id == room_id,
            StudyRoomParticipant.user_id == user_id,
        )
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Study room membership required")
    return room


@router.get("", response_model=list[StudyRoomOut])
def list_study_rooms(
    topic: str | None = Query(default=None),
    q: str = Query(default=""),
    db: Session = Depends(get_db),
):
    stmt = select(StudyRoom).where(StudyRoom.is_active.is_(True))
    if topic and topic.strip():
        stmt = stmt.where(StudyRoom.topic.ilike(f"%{topic.strip()}%"))
    if q.strip():
        needle = f"%{q.strip()}%"
        stmt = stmt.where(or_(StudyRoom.title.ilike(needle), StudyRoom.topic.ilike(needle)))
    return list(db.scalars(stmt.order_by(StudyRoom.created_at.desc())).all())


@router.get("/my", response_model=list[StudyRoomOut])
def list_my_study_rooms(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list(
        db.scalars(
            select(StudyRoom)
            .join(StudyRoomParticipant, StudyRoomParticipant.room_id == StudyRoom.id)
            .where(StudyRoomParticipant.user_id == current_user.id)
            .order_by(StudyRoom.created_at.desc())
        ).all()
    )


@router.post("", response_model=StudyRoomOut, status_code=status.HTTP_201_CREATED)
def create_study_room(
    payload: StudyRoomCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    room = StudyRoom(
        title=payload.title,
        topic=payload.topic,
        invite_code=f"STUDY-{uuid.uuid4().hex[:6].upper()}",
        host_id=current_user.id,
        max_participants=payload.max_participants,
    )
    db.add(room)
    db.flush()
    db.add(StudyRoomParticipant(room_id=room.id, user_id=current_user.id))
    db.commit()
    db.refresh(room)
    return room


@router.post("/join", response_model=StudyRoomOut)
def join_study_room(
    payload: StudyRoomJoinRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    room = db.scalar(select(StudyRoom).where(StudyRoom.invite_code == payload.invite_code.strip().upper()))
    if not room or not room.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active study room not found")
    count = (
        db.scalar(select(func.count(StudyRoomParticipant.id)).where(StudyRoomParticipant.room_id == room.id)) or 0
    )
    existing = db.scalar(
        select(StudyRoomParticipant).where(
            StudyRoomParticipant.room_id == room.id,
            StudyRoomParticipant.user_id == current_user.id,
        )
    )
    if not existing:
        if count >= room.max_participants:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Study room is full")
        db.add(StudyRoomParticipant(room_id=room.id, user_id=current_user.id))
        db.commit()
    return room


@router.get("/{room_id}/notes", response_model=list[StudyNoteOut])
def list_study_notes(
    room_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_room_member(db, room_id, current_user.id)
    stmt = (
        select(StudyRoomNote).where(StudyRoomNote.room_id == room_id).order_by(StudyRoomNote.created_at.desc())
    )
    return list(db.scalars(stmt).all())


@router.post("/{room_id}/notes", response_model=StudyNoteOut, status_code=status.HTTP_201_CREATED)
def add_study_note(
    room_id: int,
    payload: StudyNoteCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_room_member(db, room_id, current_user.id)
    note = StudyRoomNote(room_id=room_id, author_id=current_user.id, title=payload.title, content=payload.content)
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@router.get("/{room_id}/tasks", response_model=list[StudyTaskOut])
def list_study_tasks(
    room_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_room_member(db, room_id, current_user.id)
    return list(
        db.scalars(
            select(StudyRoomTask).where(StudyRoomTask.room_id == room_id).order_by(StudyRoomTask.id.asc())
        ).all()
    )


@router.post("/{room_id}/tasks", response_model=StudyTaskOut, status_code=status.HTTP_201_CREATED)
def add_study_task(
    room_id: int,
    payload: StudyTaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_room_member(db, room_id, current_user.id)
    task = StudyRoomTask(room_id=room_id, author_id=current_user.id, title=payload.title.strip())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.post("/{room_id}/tasks/{task_id}/toggle", response_model=StudyTaskOut)
def toggle_study_task(
    room_id: int,
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_room_member(db, room_id, current_user.id)
    task = db.scalar(select(StudyRoomTask).where(StudyRoomTask.id == task_id, StudyRoomTask.room_id == room_id))
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    task.completed = not task.completed
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("/{room_id}/timer")
def get_study_timer(
    room_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_room_member(db, room_id, current_user.id)
    timer = db.scalar(select(StudyRoomTimer).where(StudyRoomTimer.room_id == room_id))
    if not timer:
        return {"room_id": room_id, "phase": "focus", "duration_minutes": 25, "started_at": None}
    return {
        "room_id": timer.room_id,
        "phase": timer.phase,
        "duration_minutes": timer.duration_minutes,
        "started_at": timer.started_at.isoformat(),
    }


@router.post("/{room_id}/timer")
def set_study_timer(
    room_id: int,
    payload: StudyTimerSet,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    room = _require_room_member(db, room_id, current_user.id)
    if room.host_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only room host can control timer")
    timer = db.scalar(select(StudyRoomTimer).where(StudyRoomTimer.room_id == room_id))
    now = datetime.now(UTC)
    if not timer:
        timer = StudyRoomTimer(
            room_id=room_id,
            phase=payload.phase,
            duration_minutes=payload.duration_minutes,
            started_at=now,
            updated_by_id=current_user.id,
        )
    else:
        timer.phase = payload.phase
        timer.duration_minutes = payload.duration_minutes
        timer.started_at = now
        timer.updated_by_id = current_user.id
    db.add(timer)
    db.commit()
    db.refresh(timer)
    return {
        "room_id": timer.room_id,
        "phase": timer.phase,
        "duration_minutes": timer.duration_minutes,
        "started_at": timer.started_at.isoformat(),
    }


@router.post("/{room_id}/close", response_model=StudyRoomOut)
def close_study_room(
    room_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    room = _require_room_member(db, room_id, current_user.id)
    if room.host_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only room host can close room")
    room.is_active = False
    db.add(room)
    db.commit()
    db.refresh(room)
    return room


@router.get("/{room_id}/summary")
def get_study_room_summary(
    room_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    room = _require_room_member(db, room_id, current_user.id)
    participants_count = int(
        db.scalar(select(func.count(StudyRoomParticipant.id)).where(StudyRoomParticipant.room_id == room_id)) or 0
    )
    notes_count = int(
        db.scalar(select(func.count(StudyRoomNote.id)).where(StudyRoomNote.room_id == room_id)) or 0
    )
    tasks_total = int(
        db.scalar(select(func.count(StudyRoomTask.id)).where(StudyRoomTask.room_id == room_id)) or 0
    )
    tasks_completed = int(
        db.scalar(
            select(func.count(StudyRoomTask.id)).where(
                StudyRoomTask.room_id == room_id,
                StudyRoomTask.completed.is_(True),
            )
        )
        or 0
    )
    return {
        "room_id": room.id,
        "title": room.title,
        "topic": room.topic,
        "is_active": room.is_active,
        "participants_count": participants_count,
        "max_participants": room.max_participants,
        "notes_count": notes_count,
        "tasks_total": tasks_total,
        "tasks_completed": tasks_completed,
    }
