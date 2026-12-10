import csv
import io

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.challenge import Challenge, ChallengeParticipation, Submission
from app.models.user import User, UserRole
from app.services.analytics_v25 import (
    compute_category_accuracy,
    compute_challenge_conversion_funnel,
    compute_participant_retention,
    compute_xp_economy_report,
)

router = APIRouter(prefix="/analytics/v2", tags=["Analytics Intelligence"])


@router.get("/conversion-funnel")
def get_conversion_funnel(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return compute_challenge_conversion_funnel(db, limit=limit)


@router.get("/category-accuracy")
def get_category_accuracy(db: Session = Depends(get_db)):
    return {"categories": compute_category_accuracy(db)}


@router.get("/retention")
def get_participant_retention(
    _admin: User = Depends(require_roles(UserRole.ADMIN, UserRole.ORG_ADMIN)),
    db: Session = Depends(get_db),
):
    return compute_participant_retention(db)


@router.get("/xp-economy")
def get_xp_economy(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    return compute_xp_economy_report(db)


@router.get("/export/platform.csv")
def export_platform_analytics_csv(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    categories = compute_category_accuracy(db)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["category", "submissions", "passed", "pass_rate_percent", "average_score"])
    for row in categories:
        writer.writerow(
            [
                row["category"],
                row["submissions"],
                row["passed"],
                row["pass_rate_percent"],
                row["average_score"],
            ]
        )
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="questarena_category_analytics.csv"'},
    )


def _require_challenge_organizer(db: Session, challenge_id: int, user: User) -> Challenge:
    ch = db.get(Challenge, challenge_id)
    if not ch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    if ch.creator_id != user.id and user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Organizer access required")
    return ch


@router.get("/organizer/challenges/{challenge_id}/funnel")
def get_organizer_challenge_funnel(
    challenge_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ch = _require_challenge_organizer(db, challenge_id, current_user)
    registered_count = (
        db.scalar(
            select(func.count(ChallengeParticipation.id)).where(ChallengeParticipation.challenge_id == ch.id)
        )
        or 0
    )
    submitted_users = (
        db.scalar(
            select(func.count(distinct(Submission.user_id))).where(Submission.challenge_id == ch.id)
        )
        or 0
    )
    total_submissions = (
        db.scalar(select(func.count(Submission.id)).where(Submission.challenge_id == ch.id)) or 0
    )
    passed_users = (
        db.scalar(
            select(func.count(distinct(Submission.user_id))).where(
                Submission.challenge_id == ch.id,
                Submission.passed.is_(True),
            )
        )
        or 0
    )
    avg_score = db.scalar(select(func.avg(Submission.score)).where(Submission.challenge_id == ch.id))
    pass_rate = round((passed_users / submitted_users) * 100.0, 2) if submitted_users > 0 else 0.0
    drop_off = (
        round(((registered_count - submitted_users) / registered_count) * 100.0, 2)
        if registered_count > 0
        else 0.0
    )
    return {
        "challenge_id": ch.id,
        "title": ch.title,
        "registered_count": int(registered_count),
        "submitted_users_count": int(submitted_users),
        "total_submissions": int(total_submissions),
        "passed_users_count": int(passed_users),
        "pass_rate_percent": pass_rate,
        "drop_off_rate_percent": max(0.0, drop_off),
        "average_score": round(float(avg_score), 2) if avg_score is not None else 0.0,
    }


@router.get("/organizer/challenges/{challenge_id}/export")
def export_organizer_challenge_csv(
    challenge_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ch = _require_challenge_organizer(db, challenge_id, current_user)
    rows = db.execute(
        select(Submission, User.username)
        .join(User, User.id == Submission.user_id)
        .where(Submission.challenge_id == ch.id)
        .order_by(Submission.id.asc())
    ).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["submission_id", "user_id", "username", "status", "score", "passed", "submitted_at"])
    for sub, uname in rows:
        writer.writerow(
            [
                sub.id,
                sub.user_id,
                uname,
                sub.status.value,
                sub.score,
                sub.passed,
                sub.submitted_at.isoformat() if sub.submitted_at else "",
            ]
        )
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="challenge_{ch.id}_submissions.csv"'},
    )
