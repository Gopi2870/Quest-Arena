from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.challenge import (
    Challenge,
    ChallengeCategory,
    ChallengeParticipation,
    ParticipationStatus,
    Submission,
    SubmissionStatus,
)
from app.models.design_review import DesignReview
from app.models.user import User, UserRole
from app.services.coding_sandbox import get_sandbox_provider
from app.services.gamification_service import award_xp

router = APIRouter(prefix="/assessments", tags=["Assessment Engines"])


class CodeRunRequest(BaseModel):
    language: str = "python"
    code: str
    stdin: str = ""
    provider: str | None = None


class CodeRunResponse(BaseModel):
    stdout: str
    stderr: str
    exit_code: int
    runtime_ms: int
    provider: str


class DesignReviewCreate(BaseModel):
    rubric_scores: dict[str, float] = Field(default_factory=dict)
    comments: str = Field(default="", max_length=2000)


class DesignReviewOut(BaseModel):
    id: int
    submission_id: int
    reviewer_id: int
    rubric_scores: dict[str, float]
    total_score: float
    comments: str
    created_at: datetime

    model_config = {"from_attributes": True}


@router.post("/coding/run", response_model=CodeRunResponse)
def run_code_sandbox(
    payload: CodeRunRequest,
    _: User = Depends(get_current_user),
):
    """Dry-run code in the configured coding sandbox without consuming a submission attempt."""
    provider = get_sandbox_provider(payload.provider)
    res = provider.execute(language=payload.language, code=payload.code, stdin=payload.stdin)
    return CodeRunResponse(
        stdout=res.stdout,
        stderr=res.stderr,
        exit_code=res.exit_code,
        runtime_ms=res.runtime_ms,
        provider=res.provider,
    )


@router.get("/design/{submission_id}/reviews", response_model=list[DesignReviewOut])
def list_design_reviews(
    submission_id: int,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    submission = db.get(Submission, submission_id)
    if not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")
    stmt = select(DesignReview).where(DesignReview.submission_id == submission_id).order_by(DesignReview.created_at.desc())
    return list(db.scalars(stmt).all())


@router.post("/design/{submission_id}/reviews", response_model=DesignReviewOut, status_code=status.HTTP_201_CREATED)
def submit_design_review(
    submission_id: int,
    payload: DesignReviewCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    submission = db.get(Submission, submission_id)
    if not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")
    if submission.category != ChallengeCategory.DESIGN:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reviews only apply to design submissions")

    challenge = db.get(Challenge, submission.challenge_id)
    is_privileged = (
        current_user.role in (UserRole.ADMIN, UserRole.REVIEWER, UserRole.ORG_ADMIN)
        or (challenge and challenge.creator_id == current_user.id)
    )
    if not is_privileged:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Reviewer, creator, or admin role required")
    if not payload.rubric_scores:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="rubric_scores must not be empty")

    # Normalize rubric scores (assumed 0-10 scale or 0-100 scale)
    values = [float(v) for v in payload.rubric_scores.values()]
    avg = sum(values) / len(values)
    total_score = round(avg * 10.0 if max(values) <= 10.0 else avg, 2)
    total_score = max(0.0, min(100.0, total_score))

    review = DesignReview(
        submission_id=submission_id,
        reviewer_id=current_user.id,
        rubric_scores=payload.rubric_scores,
        total_score=total_score,
        comments=payload.comments,
    )
    db.add(review)
    db.flush()

    all_reviews = list(db.scalars(select(DesignReview).where(DesignReview.submission_id == submission_id)).all())
    agg_score = round(sum(r.total_score for r in all_reviews) / len(all_reviews), 2)
    submission.score = agg_score
    submission.passed = agg_score >= 60.0
    submission.status = SubmissionStatus.REVIEWED
    submission.graded_at = datetime.now(timezone.utc)
    submission.feedback = {
        "review_count": len(all_reviews),
        "latest_comments": payload.comments,
        "average_score": agg_score,
    }
    db.add(submission)

    if submission.passed:
        participation = db.scalar(
            select(ChallengeParticipation).where(
                ChallengeParticipation.challenge_id == submission.challenge_id,
                ChallengeParticipation.user_id == submission.user_id,
            )
        )
        if participation:
            participation.status = ParticipationStatus.COMPLETED
            participation.completed_at = datetime.now(timezone.utc)
            db.add(participation)
        if challenge:
            award_xp(
                db,
                user_id=submission.user_id,
                amount=challenge.xp_reward,
                reason=f"Passed design challenge: {challenge.title}",
                reference_key=f"challenge:{challenge.id}:user:{submission.user_id}",
            )

    db.commit()
    db.refresh(review)
    return review
