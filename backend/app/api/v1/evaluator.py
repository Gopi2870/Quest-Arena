from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.challenge import Challenge, ChallengeCategory, Submission, SubmissionStatus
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
