import re
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, get_optional_user
from app.models.assessment_v34 import AssessmentScheduleWindow
from app.models.challenge import (
    Challenge,
    ChallengeCategory,
    ChallengeDifficulty,
    ChallengeParticipation,
    ChallengeStatus,
    ParticipationStatus,
    Submission,
    SubmissionStatus,
)
from app.models.challenge_ext import ExecutionJobStatus, SubmissionExecutionJob
from app.models.user import User, UserRole
from app.schemas.challenge import (
    ChallengeCreate,
    ChallengeOut,
    ChallengeUpdate,
    ParticipationOut,
    SubmissionCreate,
    SubmissionOut,
)
from app.services.code_quality import analyze_python_code
from app.services.coding_sandbox import evaluate_coding_submission
from app.services.gamification_service import award_xp
from app.services.quiz_engine import evaluate_quiz_submission

router = APIRouter(prefix="/challenges", tags=["Challenges"])


def _slugify(title: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "challenge"
    return f"{base[:180]}-{uuid.uuid4().hex[:8]}"


@router.get("", response_model=list[ChallengeOut])
def list_challenges(
    category: ChallengeCategory | None = None,
    difficulty: ChallengeDifficulty | None = None,
    status_filter: ChallengeStatus | None = Query(default=ChallengeStatus.PUBLISHED, alias="status"),
    search: str | None = None,
    my_created: bool = False,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    stmt = select(Challenge)
    if category is not None:
        stmt = stmt.where(Challenge.category == category)
    if difficulty is not None:
        stmt = stmt.where(Challenge.difficulty == difficulty)
    if status_filter is not None:
        stmt = stmt.where(Challenge.status == status_filter)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(or_(Challenge.title.ilike(pattern), Challenge.description.ilike(pattern)))
    if my_created:
        if not current_user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
        stmt = stmt.where(Challenge.creator_id == current_user.id)
    else:
        stmt = stmt.where(Challenge.is_private.is_(False))

    return list(db.scalars(stmt.order_by(Challenge.created_at.desc())).all())


@router.post("", response_model=ChallengeOut, status_code=status.HTTP_201_CREATED)
def create_challenge(
    payload: ChallengeCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    challenge = Challenge(
        title=payload.title,
        slug=_slugify(payload.title),
        description=payload.description,
        category=payload.category,
        difficulty=payload.difficulty,
        status=payload.status,
        xp_reward=payload.xp_reward,
        time_limit_minutes=payload.time_limit_minutes,
        max_attempts=payload.max_attempts,
        is_private=payload.is_private,
        organization_id=payload.organization_id,
        config=payload.config,
        creator_id=current_user.id,
    )
    db.add(challenge)
    db.commit()
    db.refresh(challenge)
    return challenge


@router.get("/my/participations", response_model=list[ParticipationOut])
def my_participations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(ChallengeParticipation)
        .where(ChallengeParticipation.user_id == current_user.id)
        .order_by(ChallengeParticipation.registered_at.desc())
    )
    return list(db.scalars(stmt).all())


@router.get("/{challenge_id}", response_model=ChallengeOut)
def get_challenge(challenge_id: int, db: Session = Depends(get_db)):
    challenge = db.get(Challenge, challenge_id)
    if not challenge:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    return challenge


@router.patch("/{challenge_id}", response_model=ChallengeOut)
def update_challenge(
    challenge_id: int,
    payload: ChallengeUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    challenge = db.get(Challenge, challenge_id)
    if not challenge:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    if challenge.creator_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to update challenge")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(challenge, field, value)
    db.add(challenge)
    db.commit()
    db.refresh(challenge)
    return challenge


@router.delete("/{challenge_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_challenge(
    challenge_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    challenge = db.get(Challenge, challenge_id)
    if not challenge:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    if challenge.creator_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to delete challenge")
    db.delete(challenge)
    db.commit()


@router.post("/{challenge_id}/register", response_model=ParticipationOut, status_code=status.HTTP_201_CREATED)
def register_for_challenge(
    challenge_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    challenge = db.get(Challenge, challenge_id)
    if not challenge:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    if challenge.status != ChallengeStatus.PUBLISHED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot register for challenge in '{challenge.status.value}' status",
        )
    schedule = db.scalar(
        select(AssessmentScheduleWindow).where(AssessmentScheduleWindow.challenge_id == challenge_id)
    )
    if schedule:
        closes = schedule.closes_at if schedule.closes_at.tzinfo else schedule.closes_at.replace(tzinfo=UTC)
        if datetime.now(UTC) > closes and not schedule.allow_late_submission:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Challenge registration deadline has passed",
            )

    existing = db.scalar(
        select(ChallengeParticipation).where(
            ChallengeParticipation.challenge_id == challenge_id,
            ChallengeParticipation.user_id == current_user.id,
        )
    )
    if existing:
        return existing

    participation = ChallengeParticipation(
        challenge_id=challenge_id,
        user_id=current_user.id,
        status=ParticipationStatus.REGISTERED,
    )
    db.add(participation)
    db.commit()
    db.refresh(participation)
    return participation


@router.get("/{challenge_id}/submissions", response_model=list[SubmissionOut])
def list_challenge_submissions(
    challenge_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    challenge = db.get(Challenge, challenge_id)
    if not challenge:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")

    stmt = select(Submission).where(Submission.challenge_id == challenge_id)
    if current_user.role not in (UserRole.ADMIN, UserRole.REVIEWER) and challenge.creator_id != current_user.id:
        stmt = stmt.where(Submission.user_id == current_user.id)
    return list(db.scalars(stmt.order_by(Submission.submitted_at.desc())).all())


@router.post("/{challenge_id}/transition", response_model=ChallengeOut)
def transition_challenge_status(
    challenge_id: int,
    target_status: ChallengeStatus = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Organizer/Admin status transition with lifecycle validation."""
    challenge = db.get(Challenge, challenge_id)
    if not challenge:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    if challenge.creator_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to transition challenge")

    allowed_transitions = {
        ChallengeStatus.DRAFT: {ChallengeStatus.PUBLISHED, ChallengeStatus.ARCHIVED},
        ChallengeStatus.PUBLISHED: {ChallengeStatus.ARCHIVED},
        ChallengeStatus.ARCHIVED: {ChallengeStatus.PUBLISHED} if current_user.role == UserRole.ADMIN else set(),
    }
    if target_status != challenge.status and target_status not in allowed_transitions.get(challenge.status, set()):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Invalid transition from '{challenge.status.value}' to '{target_status.value}'",
        )
    challenge.status = target_status
    db.commit()
    db.refresh(challenge)
    return challenge


@router.get("/{challenge_id}/eligibility")
def check_challenge_eligibility(
    challenge_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Report whether the user is eligible to submit and remaining attempts."""
    challenge = db.get(Challenge, challenge_id)
    if not challenge:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    attempts = (
        db.scalar(
            select(func.count(Submission.id)).where(
                Submission.challenge_id == challenge_id,
                Submission.user_id == current_user.id,
            )
        )
        or 0
    )
    deadline_ok = True
    schedule = db.scalar(
        select(AssessmentScheduleWindow).where(AssessmentScheduleWindow.challenge_id == challenge_id)
    )
    if schedule:
        now = datetime.now(UTC)
        opens = schedule.opens_at if schedule.opens_at.tzinfo else schedule.opens_at.replace(tzinfo=UTC)
        closes = schedule.closes_at if schedule.closes_at.tzinfo else schedule.closes_at.replace(tzinfo=UTC)
        deadline_ok = opens <= now <= closes or schedule.allow_late_submission
    eligible = challenge.status == ChallengeStatus.PUBLISHED and deadline_ok and attempts < challenge.max_attempts
    return {
        "challenge_id": challenge_id,
        "status": challenge.status.value,
        "attempts_used": int(attempts),
        "max_attempts": challenge.max_attempts,
        "remaining_attempts": max(0, challenge.max_attempts - int(attempts)),
        "deadline_ok": deadline_ok,
        "eligible": eligible,
    }


@router.post("/{challenge_id}/submissions", response_model=SubmissionOut, status_code=status.HTTP_201_CREATED)
def submit_to_challenge(
    challenge_id: int,
    payload: SubmissionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    challenge = db.get(Challenge, challenge_id)
    if not challenge:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    if challenge.status != ChallengeStatus.PUBLISHED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot submit to challenge in '{challenge.status.value}' status",
        )

    schedule = db.scalar(
        select(AssessmentScheduleWindow).where(AssessmentScheduleWindow.challenge_id == challenge_id)
    )
    if schedule:
        now = datetime.now(UTC)
        opens = schedule.opens_at if schedule.opens_at.tzinfo else schedule.opens_at.replace(tzinfo=UTC)
        closes = schedule.closes_at if schedule.closes_at.tzinfo else schedule.closes_at.replace(tzinfo=UTC)
        if now < opens:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Assessment window has not opened yet",
            )
        if now > closes and not schedule.allow_late_submission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Assessment submission window has closed",
            )

    attempts = db.scalar(
        select(func.count(Submission.id)).where(
            Submission.challenge_id == challenge_id,
            Submission.user_id == current_user.id,
        )
    ) or 0
    if attempts >= challenge.max_attempts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum attempts ({challenge.max_attempts}) reached",
        )

    # Ensure participation record exists
    participation = db.scalar(
        select(ChallengeParticipation).where(
            ChallengeParticipation.challenge_id == challenge_id,
            ChallengeParticipation.user_id == current_user.id,
        )
    )
    if not participation:
        participation = ChallengeParticipation(
            challenge_id=challenge_id,
            user_id=current_user.id,
            status=ParticipationStatus.IN_PROGRESS,
        )
        db.add(participation)

    score = 0.0
    passed = False
    sub_status = SubmissionStatus.PENDING
    feedback: dict = {}
    graded_at = None

    if challenge.category == ChallengeCategory.CODING:
        score, passed, feedback = evaluate_coding_submission(challenge.config, payload.payload)
        if str(payload.payload.get("language", "python")).lower() == "python":
            feedback["code_quality"] = analyze_python_code(str(payload.payload.get("code", "")))
        sub_status = SubmissionStatus.GRADED
        graded_at = datetime.now(UTC)
    elif challenge.category in (ChallengeCategory.QUIZ, ChallengeCategory.APTITUDE):
        score, passed, feedback = evaluate_quiz_submission(challenge.config, payload.payload)
        sub_status = SubmissionStatus.GRADED
        graded_at = datetime.now(UTC)
    elif challenge.category == ChallengeCategory.DESIGN:
        feedback = {"message": "Awaiting reviewer rubric evaluation."}

    if passed:
        participation.status = ParticipationStatus.COMPLETED
        participation.completed_at = datetime.now(UTC)
        db.add(participation)
        award_xp(
            db,
            user_id=current_user.id,
            amount=challenge.xp_reward,
            reason=f"Completed challenge: {challenge.title}",
            reference_key=f"challenge:{challenge.id}:user:{current_user.id}",
        )

    submission = Submission(
        challenge_id=challenge_id,
        user_id=current_user.id,
        category=challenge.category,
        payload=payload.payload,
        score=score,
        passed=passed,
        status=sub_status,
        feedback=feedback,
        attempt_number=attempts + 1,
        graded_at=graded_at,
    )
    db.add(submission)
    db.flush()

    if challenge.category == ChallengeCategory.CODING:
        job = SubmissionExecutionJob(
            submission_id=submission.id,
            provider=str(feedback.get("provider", "local")),
            language=str(payload.payload.get("language", "python")),
            idempotency_key=f"sub:{submission.id}:u:{current_user.id}:a:{attempts + 1}",
            status=ExecutionJobStatus.COMPLETED if passed else ExecutionJobStatus.FAILED,
            runtime_ms=int(feedback.get("runtime_ms", 0) or 0),
            diagnostics={"passed_cases": feedback.get("passed_cases"), "total_cases": feedback.get("total_cases")},
            finished_at=datetime.now(UTC),
        )
        db.add(job)

    db.commit()
    db.refresh(submission)
    return submission
