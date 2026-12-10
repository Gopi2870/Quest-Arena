from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models.challenge import Challenge, ChallengeCategory, Submission
from app.models.design_review import DesignReview
from app.models.user import User, UserRole
from app.services.plagiarism_service import check_challenge_similarity
from app.services.sandbox_registry import (
    get_language_profile,
    list_language_profiles,
    scan_submission_safety,
)

router = APIRouter(prefix="/assessments/v2", tags=["Assessments Engine v2"])


class SafetyCheckRequest(BaseModel):
    language: str = Field(min_length=1, max_length=32)
    source_code: str = Field(min_length=1, max_length=50000)


@router.get("/languages")
def get_supported_languages():
    """Return supported sandbox programming languages and resource limits."""
    return {"languages": list_language_profiles()}


@router.post("/safety-check")
def preflight_safety_check(payload: SafetyCheckRequest):
    """Run static pre-flight check for unsupported language or disallowed syscalls."""
    profile = get_language_profile(payload.language)
    if not profile:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported language")
    safe, violations = scan_submission_safety(payload.language, payload.source_code)
    return {
        "language": profile.language,
        "display_name": profile.display_name,
        "safe": safe,
        "violations": violations,
        "limits": {
            "max_cpu_ms": profile.max_cpu_ms,
            "max_memory_kb": profile.max_memory_kb,
        },
    }


@router.post("/submissions/{submission_id}/similarity")
def check_submission_similarity(
    submission_id: int,
    threshold: float = Query(default=0.85, ge=0.1, le=1.0),
    _reviewer: User = Depends(require_roles(UserRole.ADMIN, UserRole.ORG_ADMIN, UserRole.REVIEWER)),
    db: Session = Depends(get_db),
):
    """Compare a coding submission against peer submissions on the same challenge."""
    sub = db.get(Submission, submission_id)
    if not sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")
    return check_challenge_similarity(db, sub, threshold=threshold)


@router.get("/quiz/{challenge_id}/item-analysis")
def quiz_item_analysis(
    challenge_id: int,
    _reviewer: User = Depends(require_roles(UserRole.ADMIN, UserRole.ORG_ADMIN, UserRole.REVIEWER)),
    db: Session = Depends(get_db),
):
    """Compute per-question accuracy across persisted quiz/aptitude submissions."""
    challenge = db.get(Challenge, challenge_id)
    if not challenge:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    if challenge.category not in {ChallengeCategory.QUIZ, ChallengeCategory.APTITUDE}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Not a quiz or aptitude challenge")

    questions = (challenge.config or {}).get("questions") or []
    subs = db.scalars(select(Submission).where(Submission.challenge_id == challenge_id)).all()

    correct_counts: dict[int, int] = defaultdict(int)
    attempt_counts: dict[int, int] = defaultdict(int)
    for sub in subs:
        answers = (sub.payload or {}).get("answers") or {}
        for idx, q in enumerate(questions):
            key = str(idx)
            if key in answers or idx in answers:
                attempt_counts[idx] += 1
                chosen = answers.get(key, answers.get(idx))
                if chosen == q.get("correct_index"):
                    correct_counts[idx] += 1

    items = []
    for idx, q in enumerate(questions):
        attempts = attempt_counts[idx]
        correct = correct_counts[idx]
        items.append(
            {
                "question_index": idx,
                "prompt": q.get("prompt", ""),
                "attempts": attempts,
                "correct": correct,
                "accuracy_percent": round((correct / attempts) * 100.0, 2) if attempts else 0.0,
            }
        )
    return {
        "challenge_id": challenge_id,
        "total_submissions": len(subs),
        "items": items,
    }


@router.get("/evaluators/performance")
def evaluator_performance_summary(
    _admin: User = Depends(require_roles(UserRole.ADMIN, UserRole.ORG_ADMIN)),
    db: Session = Depends(get_db),
):
    """Summarize design review throughput and average rubric scores per evaluator."""
    rows = db.execute(
        select(
            DesignReview.reviewer_id,
            func.count(DesignReview.id),
            func.avg(DesignReview.total_score),
        ).group_by(DesignReview.reviewer_id)
    ).all()

    evaluators = []
    for reviewer_id, count, avg_score in rows:
        user = db.get(User, reviewer_id)
        evaluators.append(
            {
                "reviewer_id": reviewer_id,
                "username": user.username if user else f"user-{reviewer_id}",
                "reviews_completed": int(count),
                "average_score": round(float(avg_score or 0.0), 2),
            }
        )
    return {"evaluators": evaluators}
