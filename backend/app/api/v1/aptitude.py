from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.aptitude import AptitudePracticeSession
from app.models.question_bank import QuestionBankItem
from app.models.user import User
from app.services.aptitude_engine import (
    APTITUDE_DOMAINS,
    build_aptitude_questions,
    recommend_next_difficulty,
)
from app.services.gamification_service import award_xp
from app.services.quiz_engine import evaluate_quiz_submission

router = APIRouter(prefix="/aptitude", tags=["Aptitude Intelligence"])


class StartPracticeRequest(BaseModel):
    domain: str = Field(default="numerical")
    difficulty: str = Field(default="medium")
    question_count: int = Field(default=3, ge=1, le=20)


class SubmitPracticeRequest(BaseModel):
    answers: dict[str, str] = Field(default_factory=dict)
    duration_seconds: int = Field(default=30, ge=1, le=7200)


@router.get("/domains")
def list_aptitude_domains():
    return [{"id": k, **v} for k, v in APTITUDE_DOMAINS.items()]


@router.post("/practice/start", status_code=status.HTTP_201_CREATED)
def start_aptitude_practice(
    payload: StartPracticeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.domain not in APTITUDE_DOMAINS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported aptitude domain")

    db_items = list(
        db.scalars(
            select(QuestionBankItem).where(
                QuestionBankItem.category == "aptitude",
                QuestionBankItem.topic.ilike(f"%{payload.domain}%"),
            )
        ).all()
    )
    questions = build_aptitude_questions(payload.domain, payload.question_count, db_items=db_items)

    session = AptitudePracticeSession(
        user_id=current_user.id,
        domain=payload.domain,
        difficulty=payload.difficulty,
        questions_snapshot=questions,
        status="in_progress",
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    # Strip correct_answer & explanation from active session response
    public_questions = [
        {"id": q["id"], "prompt": q["prompt"], "options": q["options"]}
        for q in session.questions_snapshot
    ]
    return {
        "session_id": session.id,
        "domain": session.domain,
        "difficulty": session.difficulty,
        "questions": public_questions,
    }


@router.post("/practice/{session_id}/submit")
def submit_aptitude_practice(
    session_id: int,
    payload: SubmitPracticeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = db.get(AptitudePracticeSession, session_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Practice session not found")
    if session.status == "completed":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Practice session already submitted")

    config = {"questions": session.questions_snapshot, "passing_score": 60.0}
    score, passed, details = evaluate_quiz_submission(config, {"answers": payload.answers})

    total_q = max(1, len(session.questions_snapshot))
    accuracy = round((details.get("correct_count", 0) / total_q) * 100.0, 2)
    avg_sec = round(payload.duration_seconds / total_q, 2)
    next_diff = recommend_next_difficulty(session.difficulty, accuracy)

    session.answers_submitted = payload.answers
    session.score = score
    session.accuracy_percent = accuracy
    session.duration_seconds = payload.duration_seconds
    session.status = "completed"
    session.completed_at = datetime.now(UTC)
    db.add(session)

    xp_earned = max(10, int(round(score * 0.5)))
    award_xp(
        db,
        user_id=current_user.id,
        amount=xp_earned,
        reason=f"Aptitude practice ({session.domain})",
        reference_key=f"aptitude:{session.id}",
    )
    db.commit()

    return {
        "session_id": session.id,
        "domain": session.domain,
        "score": score,
        "passed": passed,
        "accuracy_percent": accuracy,
        "avg_seconds_per_question": avg_sec,
        "recommended_next_difficulty": next_diff,
        "xp_earned": xp_earned,
        "breakdown": details.get("breakdown", []),
    }


@router.get("/analytics/my")
def get_my_aptitude_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sessions = list(
        db.scalars(
            select(AptitudePracticeSession)
            .where(
                AptitudePracticeSession.user_id == current_user.id,
                AptitudePracticeSession.status == "completed",
            )
            .order_by(desc(AptitudePracticeSession.completed_at))
        ).all()
    )
    by_domain: dict[str, list[AptitudePracticeSession]] = {}
    for s in sessions:
        by_domain.setdefault(s.domain, []).append(s)

    domain_stats = []
    for dom, rows in by_domain.items():
        avg_acc = round(sum(r.accuracy_percent for r in rows) / len(rows), 2)
        avg_dur = round(sum(r.duration_seconds for r in rows) / len(rows), 2)
        total_qs = sum(max(1, len(r.questions_snapshot or [])) for r in rows)
        total_dur = sum(r.duration_seconds for r in rows)
        avg_sec_q = round(total_dur / total_qs, 2) if total_qs else 0.0
        speed_rating = "fast" if avg_sec_q <= 20 else ("steady" if avg_sec_q <= 45 else "needs_pacing")
        domain_stats.append(
            {
                "domain": dom,
                "sessions_completed": len(rows),
                "average_accuracy_percent": avg_acc,
                "average_duration_seconds": avg_dur,
                "avg_seconds_per_question": avg_sec_q,
                "speed_rating": speed_rating,
                "recommended_next_difficulty": recommend_next_difficulty(rows[0].difficulty, avg_acc),
            }
        )
    domain_stats.sort(key=lambda d: d["average_accuracy_percent"])
    weakest_domain = domain_stats[0]["domain"] if domain_stats else None
    strongest_domain = domain_stats[-1]["domain"] if domain_stats else None
    return {
        "total_completed_sessions": len(sessions),
        "weakest_domain": weakest_domain,
        "strongest_domain": strongest_domain,
        "domains": domain_stats,
    }


@router.get("/recommendations/my")
def get_my_aptitude_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Recommend targeted aptitude practice domains based on accuracy and pacing."""
    analytics = get_my_aptitude_analytics(current_user=current_user, db=db)
    seen = {d["domain"]: d for d in analytics["domains"]}
    recs = []
    for dom in APTITUDE_DOMAINS:
        stat = seen.get(dom)
        if not stat:
            recs.append(
                {
                    "domain": dom,
                    "priority": "high",
                    "recommended_difficulty": "easy",
                    "reason": "No completed sessions yet; establish baseline accuracy.",
                }
            )
        elif stat["average_accuracy_percent"] < 70.0:
            recs.append(
                {
                    "domain": dom,
                    "priority": "high",
                    "recommended_difficulty": stat["recommended_next_difficulty"],
                    "reason": f"Accuracy is {stat['average_accuracy_percent']}%; focus on fundamentals and pacing ({stat['speed_rating']}).",
                }
            )
        else:
            recs.append(
                {
                    "domain": dom,
                    "priority": "normal",
                    "recommended_difficulty": stat["recommended_next_difficulty"],
                    "reason": f"Strong {stat['average_accuracy_percent']}% accuracy; advance difficulty.",
                }
            )
    recs.sort(key=lambda r: 0 if r["priority"] == "high" else 1)
    return {
        "weakest_domain": analytics["weakest_domain"],
        "recommendations": recs,
    }


@router.get("/history/my")
def get_my_aptitude_history(
    domain: str | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(AptitudePracticeSession).where(AptitudePracticeSession.user_id == current_user.id)
    if domain:
        stmt = stmt.where(AptitudePracticeSession.domain == domain.strip().lower())
    rows = list(db.scalars(stmt.order_by(desc(AptitudePracticeSession.id)).limit(limit)).all())
    return [
        {
            "session_id": s.id,
            "domain": s.domain,
            "difficulty": s.difficulty,
            "status": s.status,
            "accuracy_percent": s.accuracy_percent,
            "duration_seconds": s.duration_seconds,
            "completed_at": s.completed_at.isoformat() if s.completed_at else None,
        }
        for s in rows
    ]


@router.get("/leaderboard")
def get_aptitude_leaderboard(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(
            User.username,
            func.count(AptitudePracticeSession.id).label("drills_completed"),
            func.avg(AptitudePracticeSession.accuracy_percent).label("avg_accuracy"),
        )
        .join(User, User.id == AptitudePracticeSession.user_id)
        .where(AptitudePracticeSession.status == "completed")
        .group_by(User.id, User.username)
        .order_by(desc("avg_accuracy"), desc("drills_completed"))
        .limit(limit)
    ).all()
    return [
        {
            "rank": idx,
            "username": r.username,
            "drills_completed": int(r.drills_completed),
            "average_accuracy_percent": round(float(r.avg_accuracy), 2) if r.avg_accuracy is not None else 0.0,
        }
        for idx, r in enumerate(rows, start=1)
    ]
