from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.challenge import Challenge, Submission
from app.models.gamification import XPTransaction
from app.models.user import User
from app.services.reporting_service import build_category_matrix, build_user_timeline, export_submissions_csv

router = APIRouter(prefix="/analytics", tags=["Analytics & Reporting"])


@router.get("/user/timeline")
def get_user_timeline(
    days: int = Query(default=30, ge=1, le=365),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"days": days, "series": build_user_timeline(db, current_user, days=days)}


@router.get("/user/matrix")
def get_user_category_matrix(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"categories": build_category_matrix(db, current_user)}


@router.get("/export/submissions.csv")
def download_submissions_csv(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    csv_text = export_submissions_csv(db, current_user)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="questarena_submissions.csv"'},
    )


@router.get("/user/summary")
def get_user_analytics_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    total_subs = (
        db.scalar(select(func.count(Submission.id)).where(Submission.user_id == current_user.id)) or 0
    )
    passed_subs = (
        db.scalar(
            select(func.count(Submission.id)).where(
                Submission.user_id == current_user.id, Submission.passed.is_(True)
            )
        )
        or 0
    )
    avg_score = db.scalar(select(func.avg(Submission.score)).where(Submission.user_id == current_user.id))
    challenges_completed = (
        db.scalar(
            select(func.count(func.distinct(Submission.challenge_id))).where(
                Submission.user_id == current_user.id, Submission.passed.is_(True)
            )
        )
        or 0
    )
    cutoff = datetime.now(UTC) - timedelta(days=30)
    xp_30d = (
        db.scalar(
            select(func.coalesce(func.sum(XPTransaction.amount), 0)).where(
                XPTransaction.user_id == current_user.id,
                XPTransaction.amount > 0,
                XPTransaction.created_at >= cutoff,
            )
        )
        or 0
    )
    pass_rate = round((passed_subs / total_subs) * 100.0, 2) if total_subs > 0 else 0.0
    return {
        "user_id": current_user.id,
        "username": current_user.username,
        "xp": current_user.xp,
        "level": current_user.level,
        "streak_days": current_user.streak_days,
        "total_submissions": int(total_subs),
        "passed_submissions": int(passed_subs),
        "pass_rate": pass_rate,
        "average_score": round(float(avg_score), 2) if avg_score is not None else 0.0,
        "challenges_completed": int(challenges_completed),
        "xp_earned_last_30_days": int(xp_30d),
    }


@router.get("/user/difficulty-breakdown")
def get_user_difficulty_breakdown(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(
            Challenge.difficulty,
            func.count(Submission.id).label("attempts"),
            func.sum(case((Submission.passed.is_(True), 1), else_=0)).label("passed"),
            func.avg(Submission.score).label("avg_score"),
        )
        .join(Challenge, Challenge.id == Submission.challenge_id)
        .where(Submission.user_id == current_user.id)
        .group_by(Challenge.difficulty)
    ).all()
    return [
        {
            "difficulty": diff.value,
            "attempts": int(attempts),
            "passed": int(passed or 0),
            "pass_rate": round((int(passed or 0) / int(attempts)) * 100.0, 2) if attempts else 0.0,
            "average_score": round(float(avg_score), 2) if avg_score is not None else 0.0,
        }
        for diff, attempts, passed, avg_score in rows
    ]
