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


@router.get("/my")
def list_my_quiz_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = list(
        db.scalars(
            select(QuizSession)
            .where(QuizSession.user_id == current_user.id)
            .order_by(QuizSession.id.desc())
            .limit(30)
        ).all()
    )
    return [
        {
            "session_id": s.id,
            "challenge_id": s.challenge_id,
            "status": s.status,
            "score": s.score,
            "passed": s.passed,
            "started_at": s.started_at.isoformat(),
            "submitted_at": s.submitted_at.isoformat() if s.submitted_at else None,
        }
        for s in rows
    ]


@router.get("/{session_id}/review")
def review_quiz_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = db.get(QuizSession, session_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz session not found")
    if session.status == "in_progress":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Complete the quiz before viewing answer review",
        )
    challenge = db.get(Challenge, session.challenge_id)
    questions = list((challenge.config or {}).get("questions") or []) if challenge else []
    by_id = {str(q.get("id", idx)): q for idx, q in enumerate(questions)}
    saved = dict(session.saved_answers or {})
    items = []
    for qid in session.question_order or list(by_id.keys()):
        q = by_id.get(str(qid))
        if not q:
            continue
        selected = saved.get(str(qid))
        correct = q.get("correct_answer")
        items.append(
            {
                "id": str(qid),
                "prompt": q.get("prompt", ""),
                "selected_answer": selected,
                "correct_answer": correct,
                "is_correct": selected == correct,
                "explanation": q.get("explanation", ""),
            }
        )
    return {
        "session_id": session.id,
        "challenge_id": session.challenge_id,
        "status": session.status,
        "score": session.score,
        "passed": session.passed,
        "items": items,
    }


@router.get("/my-stats")
def get_my_quiz_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sessions = list(
        db.scalars(select(QuizSession).where(QuizSession.user_id == current_user.id)).all()
    )
    if not sessions:
        return {
            "total_sessions": 0,
            "completed_sessions": 0,
            "in_progress_sessions": 0,
            "passed_sessions": 0,
            "pass_rate": 0.0,
            "average_score": 0.0,
            "best_score": 0.0,
        }
    completed = [s for s in sessions if s.status != "in_progress"]
    passed = [s for s in completed if s.passed]
    scores = [float(s.score or 0.0) for s in completed]
    return {
        "total_sessions": len(sessions),
        "completed_sessions": len(completed),
        "in_progress_sessions": len(sessions) - len(completed),
        "passed_sessions": len(passed),
        "pass_rate": round((len(passed) / len(completed)) * 100.0, 2) if completed else 0.0,
        "average_score": round(sum(scores) / len(scores), 2) if scores else 0.0,
        "best_score": max(scores) if scores else 0.0,
    }
