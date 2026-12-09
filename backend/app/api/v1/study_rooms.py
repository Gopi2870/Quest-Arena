import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.study_room import StudyRoom, StudyRoomNote, StudyRoomParticipant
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


@router.get("", response_model=list[StudyRoomOut])
def list_study_rooms(db: Session = Depends(get_db)):
    return list(
        db.scalars(select(StudyRoom).where(StudyRoom.is_active.is_(True)).order_by(StudyRoom.created_at.desc())).all()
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
    member = db.scalar(
        select(StudyRoomParticipant).where(
            StudyRoomParticipant.room_id == room_id,
            StudyRoomParticipant.user_id == current_user.id,
        )
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Join the study room to view notes")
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
    member = db.scalar(
        select(StudyRoomParticipant).where(
            StudyRoomParticipant.room_id == room_id,
            StudyRoomParticipant.user_id == current_user.id,
        )
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Join the study room to post notes")
    note = StudyRoomNote(room_id=room_id, author_id=current_user.id, title=payload.title, content=payload.content)
    db.add(note)
    db.commit()
    db.refresh(note)
    return note
