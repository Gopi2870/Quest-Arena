from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.challenge import Challenge, ChallengeCategory, Submission, SubmissionStatus
from app.models.design_review import DesignReview
from app.models.design_v2 import DesignEvaluatorAssignment
from app.models.user import User, UserRole
from app.services.assessment_analytics import compute_challenge_analytics

router = APIRouter(prefix="/evaluator", tags=["Evaluator & Organizer"])


@router.get("/pending-designs")
def list_pending_design_submissions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List pending design submissions for reviewers, admins, or challenge creators."""
    stmt = (
        select(Submission, Challenge.title, Challenge.creator_id)
        .join(Challenge, Challenge.id == Submission.challenge_id)
        .where(
            Submission.category == ChallengeCategory.DESIGN,
            Submission.status == SubmissionStatus.PENDING,
        )
        .order_by(Submission.submitted_at.asc())
    )
    rows = db.execute(stmt).all()
    is_global_reviewer = current_user.role in (UserRole.ADMIN, UserRole.REVIEWER, UserRole.ORG_ADMIN)
    result = []
    for sub, ch_title, creator_id in rows:
        if is_global_reviewer or creator_id == current_user.id:
            result.append(
                {
                    "submission_id": sub.id,
                    "challenge_id": sub.challenge_id,
                    "challenge_title": ch_title,
                    "user_id": sub.user_id,
                    "payload": sub.payload,
                    "submitted_at": sub.submitted_at,
                }
            )
    return result


@router.get("/organizer/overview")
def get_organizer_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return all challenges created by the current user with aggregated analytics."""
    challenges = list(
        db.scalars(
            select(Challenge).where(Challenge.creator_id == current_user.id).order_by(Challenge.created_at.desc())
        ).all()
    )
    items = []
    total_subs = 0
    for ch in challenges:
        stats = compute_challenge_analytics(db, ch.id)
        total_subs += stats["total_submissions"]
        items.append(
            {
                "id": ch.id,
                "title": ch.title,
                "category": ch.category.value,
                "difficulty": ch.difficulty.value,
                "xp_reward": ch.xp_reward,
                **stats,
            }
        )
    return {
        "creator_id": current_user.id,
        "challenges_count": len(items),
        "total_submissions": total_subs,
        "challenges": items,
    }


@router.post("/challenges/{challenge_id}/archive")
def archive_challenge(
    challenge_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ch = db.get(Challenge, challenge_id)
    if not ch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    if ch.creator_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    ch.status = "archived"
    db.add(ch)
    db.commit()
    return {"id": ch.id, "status": ch.status}


@router.get("/workload")
def get_evaluator_workload(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    completed_reviews = (
        db.scalar(select(func.count(DesignReview.id)).where(DesignReview.reviewer_id == current_user.id)) or 0
    )
    avg_given = db.scalar(select(func.avg(DesignReview.total_score)).where(DesignReview.reviewer_id == current_user.id))
    assigned_pending = (
        db.scalar(
            select(func.count(DesignEvaluatorAssignment.id)).where(
                DesignEvaluatorAssignment.evaluator_id == current_user.id,
                DesignEvaluatorAssignment.status == "assigned",
            )
        )
        or 0
    )
    global_pending = (
        db.scalar(
            select(func.count(Submission.id)).where(
                Submission.category == ChallengeCategory.DESIGN,
                Submission.status == SubmissionStatus.PENDING,
            )
        )
        or 0
    )
    return {
        "evaluator_id": current_user.id,
        "completed_reviews": int(completed_reviews),
        "average_score_given": round(float(avg_given), 2) if avg_given is not None else 0.0,
        "assigned_pending": int(assigned_pending),
        "global_pending_designs": int(global_pending),
    }


@router.get("/calibration")
def get_evaluator_calibration(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role not in (UserRole.ADMIN, UserRole.REVIEWER, UserRole.ORG_ADMIN):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Evaluator or admin access required")
    rows = db.execute(
        select(
            DesignReview.reviewer_id,
            User.username,
            func.count(DesignReview.id).label("reviews_count"),
            func.avg(DesignReview.total_score).label("avg_score"),
        )
        .join(User, User.id == DesignReview.reviewer_id)
        .group_by(DesignReview.reviewer_id, User.username)
        .order_by(func.count(DesignReview.id).desc())
    ).all()
    return {
        "reviewers": [
            {
                "reviewer_id": r.reviewer_id,
                "username": r.username,
                "reviews_count": int(r.reviews_count),
                "average_score": round(float(r.avg_score), 2) if r.avg_score is not None else 0.0,
            }
            for r in rows
        ]
    }


@router.get("/my-assignments")
def get_my_evaluator_assignments(
    status_filter: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(DesignEvaluatorAssignment, Submission.challenge_id, Challenge.title)
        .join(Submission, Submission.id == DesignEvaluatorAssignment.submission_id)
        .join(Challenge, Challenge.id == Submission.challenge_id)
        .where(DesignEvaluatorAssignment.evaluator_id == current_user.id)
    )
    if status_filter:
        stmt = stmt.where(DesignEvaluatorAssignment.status == status_filter)
    rows = db.execute(stmt.order_by(DesignEvaluatorAssignment.id.desc())).all()
    return [
        {
            "assignment_id": a.id,
            "submission_id": a.submission_id,
            "challenge_id": challenge_id,
            "challenge_title": ch_title,
            "status": a.status,
            "assigned_at": a.created_at.isoformat(),
        }
        for a, challenge_id, ch_title in rows
    ]


@router.get("/my-reviews")
def get_my_design_reviews(
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(DesignReview, Submission.challenge_id, Challenge.title)
        .join(Submission, Submission.id == DesignReview.submission_id)
        .join(Challenge, Challenge.id == Submission.challenge_id)
        .where(DesignReview.reviewer_id == current_user.id)
        .order_by(DesignReview.created_at.desc())
        .limit(limit)
    ).all()
    return [
        {
            "review_id": r.id,
            "submission_id": r.submission_id,
            "challenge_id": challenge_id,
            "challenge_title": ch_title,
            "total_score": r.total_score,
            "rubric_scores": r.rubric_scores,
            "comments": r.comments,
            "created_at": r.created_at.isoformat(),
        }
        for r, challenge_id, ch_title in rows
    ]
