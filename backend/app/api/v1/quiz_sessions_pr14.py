import random
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.challenge import Challenge, ChallengeCategory
from app.models.quiz_session_pr14 import QuizSession
from app.models.user import User
from app.services.gamification_service import award_xp
from app.services.quiz_engine import evaluate_quiz_submission

router = APIRouter(prefix="/quiz/sessions", tags=["Quiz Sessions"])


class QuizStartRequest(BaseModel):
    challenge_id: int
    randomize: bool = True


class QuizSaveAnswersRequest(BaseModel):
    answers: dict[str, Any] = Field(default_factory=dict)


def _sanitize_questions(questions: list[dict[str, Any]], order: list[str]) -> list[dict[str, Any]]:
    by_id = {str(q.get("id", idx)): q for idx, q in enumerate(questions)}
    ordered = [by_id[qid] for qid in order if qid in by_id]
    return [
        {
            "id": str(q.get("id", idx)),
            "prompt": q.get("prompt", ""),
            "type": q.get("type", "single"),
            "options": q.get("options", []),
            "points": q.get("points", 10),
        }
        for idx, q in enumerate(ordered)
    ]


def _finalize_session(db: Session, session: QuizSession, challenge: Challenge, *, auto: bool = False) -> dict:
    score, passed, details = evaluate_quiz_submission(
        challenge.config or {},
        {"answers": session.saved_answers or {}},
    )
    session.score = score
    session.passed = passed
    session.status = "auto_submitted" if auto else "submitted"
    session.submitted_at = datetime.now(UTC)
    if passed:
        award_xp(
            db,
            user_id=session.user_id,
            amount=challenge.xp_reward,
            reason=f"quiz_session:{challenge.id}",
            reference_key=f"challenge:{challenge.id}:u{session.user_id}",
        )
    db.commit()
    db.refresh(session)
    return {
        "session_id": session.id,
        "status": session.status,
        "score": session.score,
        "passed": session.passed,
        "details": details,
    }


@router.post("/start", status_code=status.HTTP_201_CREATED)
def start_or_recover_quiz_session(
    payload: QuizStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    challenge = db.get(Challenge, payload.challenge_id)
    if not challenge or challenge.category not in {ChallengeCategory.QUIZ, ChallengeCategory.APTITUDE}:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz challenge not found")

    questions = (challenge.config or {}).get("questions") or []
    existing = db.scalar(
        select(QuizSession).where(
            QuizSession.challenge_id == challenge.id,
            QuizSession.user_id == current_user.id,
            QuizSession.status == "in_progress",
        )
    )
    if existing:
        return {
            "session_id": existing.id,
            "recovered": True,
            "status": existing.status,
            "expires_at": existing.expires_at.isoformat(),
            "saved_answers": existing.saved_answers,
            "questions": _sanitize_questions(questions, existing.question_order),
        }

    order = [str(q.get("id", idx)) for idx, q in enumerate(questions)]
    if payload.randomize and len(order) > 1:
        random.shuffle(order)

    now = datetime.now(UTC)
    session = QuizSession(
        challenge_id=challenge.id,
        user_id=current_user.id,
        question_order=order,
        saved_answers={},
        status="in_progress",
        started_at=now,
        expires_at=now + timedelta(minutes=max(1, challenge.time_limit_minutes)),
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return {
        "session_id": session.id,
        "recovered": False,
        "status": session.status,
        "expires_at": session.expires_at.isoformat(),
        "saved_answers": {},
        "questions": _sanitize_questions(questions, order),
    }


@router.put("/{session_id}/answers")
def save_quiz_answers(
    session_id: int,
    payload: QuizSaveAnswersRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = db.get(QuizSession, session_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz session not found")
    if session.status != "in_progress":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Quiz session already finalized")

    now = datetime.now(UTC)
    expires = session.expires_at if session.expires_at.tzinfo else session.expires_at.replace(tzinfo=UTC)
    merged = dict(session.saved_answers or {})
    merged.update(payload.answers)
    session.saved_answers = merged

    if now > expires:
        challenge = db.get(Challenge, session.challenge_id)
        return _finalize_session(db, session, challenge, auto=True)

    db.commit()
    return {"session_id": session.id, "saved_answers": session.saved_answers, "status": session.status}


@router.post("/{session_id}/submit")
def submit_quiz_session(
    session_id: int,
    payload: QuizSaveAnswersRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = db.get(QuizSession, session_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz session not found")
    if session.status != "in_progress":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Quiz session already submitted")

    if payload and payload.answers:
        merged = dict(session.saved_answers or {})
        merged.update(payload.answers)
        session.saved_answers = merged

    challenge = db.get(Challenge, session.challenge_id)
    now = datetime.now(UTC)
    expires = session.expires_at if session.expires_at.tzinfo else session.expires_at.replace(tzinfo=UTC)
    return _finalize_session(db, session, challenge, auto=(now > expires))
