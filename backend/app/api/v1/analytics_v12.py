import json
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.aptitude import AptitudePracticeSession
from app.models.challenge import ChallengeParticipation, ParticipationStatus, Submission
from app.models.challenge_ext import SubmissionExecutionJob
from app.models.gamification import XPTransaction
from app.models.user import User
from app.services.reporting_service import build_category_matrix

router = APIRouter(prefix="/analytics", tags=["Analytics & Reporting"])


@router.get("/leaderboards/period")
def get_period_leaderboard(
    period: str = Query(default="weekly", pattern="^(weekly|monthly)$"),
    limit: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
):
    days = 7 if period == "weekly" else 30
    since = datetime.now(UTC) - timedelta(days=days)
    rows = db.execute(
        select(
            User.id,
            User.username,
            User.level,
            func.coalesce(func.sum(XPTransaction.amount), 0).label("period_xp"),
        )
        .join(XPTransaction, XPTransaction.user_id == User.id)
        .where(XPTransaction.created_at >= since, XPTransaction.amount > 0)
        .group_by(User.id, User.username, User.level)
        .order_by(desc("period_xp"), User.id.asc())
        .limit(limit)
    ).all()
    return {
        "period": period,
        "days": days,
        "entries": [
            {
                "rank": idx,
                "user_id": r.id,
                "username": r.username,
                "level": r.level,
                "period_xp": int(r.period_xp),
            }
            for idx, r in enumerate(rows, start=1)
        ],
    }


@router.get("/platform/trends")
def get_platform_trends(
    days: int = Query(default=14, ge=1, le=90),
    db: Session = Depends(get_db),
):
    since = datetime.now(UTC) - timedelta(days=days)
    subs = list(db.scalars(select(Submission).where(Submission.submitted_at >= since)).all())
    participations = list(
        db.scalars(select(ChallengeParticipation).where(ChallengeParticipation.registered_at >= since)).all()
    )
    completed_parts = sum(1 for p in participations if p.status == ParticipationStatus.COMPLETED)
    completion_rate = round((completed_parts / len(participations)) * 100.0, 2) if participations else 0.0
    unique_users = len({s.user_id for s in subs})
    avg_score = round(sum(float(s.score or 0.0) for s in subs) / len(subs), 2) if subs else 0.0
    return {
        "days": days,
        "total_submissions": len(subs),
        "active_participants": unique_users,
        "average_score": avg_score,
        "completion_rate_percent": completion_rate,
    }


@router.get("/user/speed-accuracy")
def get_user_speed_accuracy(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    apt_rows = list(
        db.scalars(
            select(AptitudePracticeSession).where(
                AptitudePracticeSession.user_id == current_user.id,
                AptitudePracticeSession.status == "completed",
            )
        ).all()
    )
    avg_accuracy = (
        round(sum(a.accuracy_percent for a in apt_rows) / len(apt_rows), 2) if apt_rows else 0.0
    )
    avg_apt_duration = (
        round(sum(a.duration_seconds for a in apt_rows) / len(apt_rows), 2) if apt_rows else 0.0
    )

    avg_runtime_ms = db.scalar(
        select(func.avg(SubmissionExecutionJob.runtime_ms))
        .join(Submission, Submission.id == SubmissionExecutionJob.submission_id)
        .where(Submission.user_id == current_user.id)
    )
    total_subs = db.scalar(select(func.count(Submission.id)).where(Submission.user_id == current_user.id)) or 0
    return {
        "user_id": current_user.id,
        "total_submissions": int(total_subs),
        "aptitude_sessions_completed": len(apt_rows),
        "average_accuracy_percent": avg_accuracy,
        "average_aptitude_duration_seconds": avg_apt_duration,
        "average_coding_runtime_ms": round(float(avg_runtime_ms), 2) if avg_runtime_ms is not None else 0.0,
    }


@router.get("/export/report.json")
def export_user_json_report(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "user": {
            "id": current_user.id,
            "username": current_user.username,
            "xp": current_user.xp,
            "level": current_user.level,
            "streak_days": current_user.streak_days,
        },
        "category_matrix": build_category_matrix(db, current_user),
    }
    return Response(
        content=json.dumps(report, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="questarena_report.json"'},
    )
