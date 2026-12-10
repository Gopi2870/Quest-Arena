from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.mentorship import MentorProfile, MentorshipSession, MentorshipStatus
from app.models.mentorship_goals_pr25 import MentorshipGoal
from app.models.user import User
from app.services.gamification_service import award_xp

router = APIRouter(prefix="/mentorship", tags=["Peer Mentorship"])


class BecomeMentorRequest(BaseModel):
    headline: str = Field(min_length=5, max_length=160)
    specialties: list[str] = Field(default_factory=lambda: ["coding", "system-design"])


class SessionRequest(BaseModel):
    mentor_user_id: int
    topic: str = Field(min_length=3, max_length=200)
    notes: str = ""


class AvailabilityRequest(BaseModel):
    is_available: bool


class GoalCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=200)


class GoalOut(BaseModel):
    id: int
    session_id: int
    title: str
    completed: bool
    completed_by_id: int | None
    created_at: datetime

    model_config = {"from_attributes": True}


class SessionOut(BaseModel):
    id: int
    mentor_user_id: int
    mentee_user_id: int
    topic: str
    notes: str
    status: MentorshipStatus
    xp_bounty: int
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("/mentors")
def list_mentors(db: Session = Depends(get_db)):
    rows = db.execute(
        select(MentorProfile, User.username, User.level)
        .join(User, User.id == MentorProfile.user_id)
        .where(MentorProfile.is_available.is_(True))
        .order_by(MentorProfile.sessions_completed.desc())
    ).all()
    return [
        {
            "id": mp.id,
            "user_id": mp.user_id,
            "username": uname,
            "level": lvl,
            "headline": mp.headline,
            "specialties": mp.specialties,
            "sessions_completed": mp.sessions_completed,
        }
        for mp, uname, lvl in rows
    ]


@router.post("/become-mentor", status_code=status.HTTP_201_CREATED)
def become_mentor(
    payload: BecomeMentorRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.scalar(select(MentorProfile).where(MentorProfile.user_id == current_user.id))
    if not profile:
        profile = MentorProfile(
            user_id=current_user.id,
            headline=payload.headline,
            specialties=payload.specialties,
        )
    else:
        profile.headline = payload.headline
        profile.specialties = payload.specialties
        profile.is_available = True
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return {
        "id": profile.id,
        "user_id": profile.user_id,
        "headline": profile.headline,
        "specialties": profile.specialties,
    }


@router.get("/sessions/my", response_model=list[SessionOut])
def my_mentorship_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(MentorshipSession)
        .where(
            or_(
                MentorshipSession.mentor_user_id == current_user.id,
                MentorshipSession.mentee_user_id == current_user.id,
            )
        )
        .order_by(MentorshipSession.created_at.desc())
    )
    return list(db.scalars(stmt).all())


@router.post("/sessions", response_model=SessionOut, status_code=status.HTTP_201_CREATED)
def request_session(
    payload: SessionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.mentor_user_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot request mentorship from yourself")
    mentor = db.scalar(select(MentorProfile).where(MentorProfile.user_id == payload.mentor_user_id))
    if not mentor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mentor profile not found")
    if not mentor.is_available:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Mentor is currently unavailable")

    sess = MentorshipSession(
        mentor_user_id=payload.mentor_user_id,
        mentee_user_id=current_user.id,
        topic=payload.topic,
        notes=payload.notes,
    )
    db.add(sess)
    db.commit()
    db.refresh(sess)
    return sess


@router.post("/availability")
def set_mentor_availability(
    payload: AvailabilityRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.scalar(select(MentorProfile).where(MentorProfile.user_id == current_user.id))
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mentor profile not found")
    profile.is_available = payload.is_available
    db.add(profile)
    db.commit()
    return {"user_id": current_user.id, "is_available": profile.is_available}


def _require_session_participant(db: Session, session_id: int, user_id: int) -> MentorshipSession:
    sess = db.get(MentorshipSession, session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    if sess.mentee_user_id != user_id and sess.mentor_user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not a participant in this session")
    return sess


@router.get("/sessions/{session_id}/goals", response_model=list[GoalOut])
def list_session_goals(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_session_participant(db, session_id, current_user.id)
    return list(
        db.scalars(
            select(MentorshipGoal)
            .where(MentorshipGoal.session_id == session_id)
            .order_by(MentorshipGoal.id.asc())
        ).all()
    )


@router.post("/sessions/{session_id}/goals", response_model=GoalOut, status_code=status.HTTP_201_CREATED)
def add_session_goal(
    session_id: int,
    payload: GoalCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_session_participant(db, session_id, current_user.id)
    goal = MentorshipGoal(session_id=session_id, title=payload.title.strip())
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal


@router.post("/sessions/{session_id}/goals/{goal_id}/toggle", response_model=GoalOut)
def toggle_session_goal(
    session_id: int,
    goal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_session_participant(db, session_id, current_user.id)
    goal = db.scalar(
        select(MentorshipGoal).where(MentorshipGoal.id == goal_id, MentorshipGoal.session_id == session_id)
    )
    if not goal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found")
    goal.completed = not goal.completed
    goal.completed_by_id = current_user.id if goal.completed else None
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal


@router.post("/sessions/{session_id}/accept", response_model=SessionOut)
def accept_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sess = _require_session_participant(db, session_id, current_user.id)
    if sess.mentor_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only assigned mentor can accept")
    if sess.status == MentorshipStatus.COMPLETED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Session already completed")
    sess.status = MentorshipStatus.ACCEPTED
    db.add(sess)
    db.commit()
    db.refresh(sess)
    return sess


@router.post("/sessions/{session_id}/complete", response_model=SessionOut)
def complete_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sess = db.get(MentorshipSession, session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    if sess.mentee_user_id != current_user.id and sess.mentor_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not a participant in this session")
    if sess.status == MentorshipStatus.COMPLETED:
        return sess

    sess.status = MentorshipStatus.COMPLETED
    sess.completed_at = datetime.now(UTC)
    db.add(sess)

    mentor_profile = db.scalar(select(MentorProfile).where(MentorProfile.user_id == sess.mentor_user_id))
    if mentor_profile:
        mentor_profile.sessions_completed += 1
        db.add(mentor_profile)

    award_xp(
        db,
        user_id=sess.mentor_user_id,
        amount=sess.xp_bounty,
        reason=f"Completed mentorship session: {sess.topic}",
        reference_key=f"mentorship:{sess.id}:mentor:{sess.mentor_user_id}",
    )
    db.commit()
    db.refresh(sess)
    return sess


@router.get("/stats")
def get_mentorship_stats(db: Session = Depends(get_db)):
    total_mentors = int(db.scalar(select(func.count(MentorProfile.id))) or 0)
    available_mentors = int(
        db.scalar(select(func.count(MentorProfile.id)).where(MentorProfile.is_available.is_(True))) or 0
    )
    total_sessions = int(db.scalar(select(func.count(MentorshipSession.id))) or 0)
    completed_sessions = int(
        db.scalar(
            select(func.count(MentorshipSession.id)).where(MentorshipSession.status == MentorshipStatus.COMPLETED)
        )
        or 0
    )
    pending_sessions = int(
        db.scalar(
            select(func.count(MentorshipSession.id)).where(MentorshipSession.status == MentorshipStatus.REQUESTED)
        )
        or 0
    )
    return {
        "total_mentors": total_mentors,
        "available_mentors": available_mentors,
        "total_sessions": total_sessions,
        "completed_sessions": completed_sessions,
        "pending_sessions": pending_sessions,
    }


@router.get("/my-summary")
def get_my_mentorship_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.scalar(select(MentorProfile).where(MentorProfile.user_id == current_user.id))
    as_mentor = list(db.scalars(select(MentorshipSession).where(MentorshipSession.mentor_user_id == current_user.id)).all())
    as_mentee = list(db.scalars(select(MentorshipSession).where(MentorshipSession.mentee_user_id == current_user.id)).all())
    completed_mentor = [s for s in as_mentor if s.status == MentorshipStatus.COMPLETED]
    completed_mentee = [s for s in as_mentee if s.status == MentorshipStatus.COMPLETED]
    return {
        "user_id": current_user.id,
        "is_mentor": profile is not None,
        "is_available": bool(profile.is_available) if profile else False,
        "sessions_as_mentor": len(as_mentor),
        "sessions_as_mentee": len(as_mentee),
        "completed_sessions": len(completed_mentor) + len(completed_mentee),
        "xp_earned_as_mentor": sum(s.xp_bounty for s in completed_mentor),
    }
