from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.ai_ext import AIFeedbackRating
from app.models.ai_log import AIInteractionLog
from app.models.challenge import Challenge, Submission
from app.models.organization import Organization, OrganizationMember
from app.models.user import User, UserRole
from app.services.code_quality import analyze_python_code

router = APIRouter(prefix="/ai", tags=["Advanced AI & ML"])


class CodeReviewRequest(BaseModel):
    code: str = Field(min_length=1, max_length=20000)
    language: str = "python"
    submission_id: int | None = None


@router.post("/code-review")
def ai_code_review(
    payload: CodeReviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Analyze code structure and optionally incorporate verified submission execution results."""
    ast_report = analyze_python_code(payload.code) if payload.language.lower() == "python" else {
        "quality_score": 75,
        "lines": len(payload.code.splitlines()),
        "functions": 0,
        "suggestions": ["Use consistent formatting and clear error handling."],
    }

    verified_execution: dict[str, Any] | None = None
    if payload.submission_id is not None:
        sub = db.get(Submission, payload.submission_id)
        if not sub or (sub.user_id != current_user.id and current_user.role != UserRole.ADMIN):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")
        verified_execution = {
            "submission_id": sub.id,
            "status": sub.status.value,
            "verified_score": sub.score,
            "feedback": sub.feedback,
        }

    suggestions = list(ast_report.get("suggestions", []))
    if verified_execution and verified_execution["verified_score"] < 100:
        suggestions.append("Review failing edge cases from your verified sandbox execution before optimizing.")

    result = {
        "provider": "heuristic-ast",
        "language": payload.language,
        "quality_score": ast_report.get("quality_score", 75),
        "metrics": {
            "lines": ast_report.get("lines", 0),
            "functions": ast_report.get("functions", 0),
        },
        "verified_execution": verified_execution,
        "suggestions": suggestions,
    }
    db.add(
        AIInteractionLog(
            user_id=current_user.id,
            action="code_review",
            provider="heuristic-ast",
            prompt_summary=f"Code review ({payload.language}, {ast_report.get('lines', 0)} lines)",
            response_payload=result,
        )
    )
    db.commit()
    return result


@router.get("/organizations/{org_id}/intelligence")
def get_organization_ai_intelligence(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Organization-scoped participant performance, assessment summary, and skill distribution."""
    org = db.get(Organization, org_id)
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")

    is_member = db.scalar(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == current_user.id,
        )
    )
    if not is_member and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Organization membership required")

    member_ids = list(
        db.scalars(
            select(OrganizationMember.user_id).where(OrganizationMember.organization_id == org_id)
        ).all()
    )
    if not member_ids:
        return {
            "organization_id": org_id,
            "organization_name": org.name,
            "member_count": 0,
            "total_submissions": 0,
            "average_score": 0.0,
            "category_distribution": {},
            "summary": "No organization members have recorded submissions yet.",
        }

    subs = list(
        db.scalars(select(Submission).where(Submission.user_id.in_(member_ids))).all()
    )
    challenges_map = {
        c.id: c.category.value
        for c in db.scalars(select(Challenge).where(Challenge.id.in_([s.challenge_id for s in subs]))).all()
    } if subs else {}

    category_stats: dict[str, dict[str, Any]] = {}
    for s in subs:
        cat = challenges_map.get(s.challenge_id, s.category.value if hasattr(s.category, "value") else str(s.category))
        entry = category_stats.setdefault(cat, {"attempts": 0, "total_score": 0.0})
        entry["attempts"] += 1
        entry["total_score"] += float(s.score or 0.0)

    distribution = {
        cat: {
            "attempts": st["attempts"],
            "average_score": round(st["total_score"] / st["attempts"], 2),
        }
        for cat, st in category_stats.items()
    }
    avg_score = round(sum(float(s.score or 0.0) for s in subs) / len(subs), 2) if subs else 0.0
    return {
        "organization_id": org_id,
        "organization_name": org.name,
        "member_count": len(member_ids),
        "total_submissions": len(subs),
        "average_score": avg_score,
        "category_distribution": distribution,
        "summary": (
            f"{org.name} has {len(member_ids)} members with {len(subs)} submissions "
            f"averaging {avg_score}% across {len(distribution)} categories."
        ),
    }


@router.get("/usage/analytics")
def get_ai_usage_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Summarize AI request volume by action/provider and average feedback rating."""
    total_requests = (
        db.scalar(
            select(func.count(AIInteractionLog.id)).where(AIInteractionLog.user_id == current_user.id)
        )
        or 0
    )
    by_action_rows = db.execute(
        select(AIInteractionLog.action, func.count(AIInteractionLog.id))
        .where(AIInteractionLog.user_id == current_user.id)
        .group_by(AIInteractionLog.action)
    ).all()
    by_provider_rows = db.execute(
        select(AIInteractionLog.provider, func.count(AIInteractionLog.id))
        .where(AIInteractionLog.user_id == current_user.id)
        .group_by(AIInteractionLog.provider)
    ).all()
    avg_rating = db.scalar(
        select(func.avg(AIFeedbackRating.rating)).where(AIFeedbackRating.user_id == current_user.id)
    )
    return {
        "total_requests": total_requests,
        "by_action": {action: count for action, count in by_action_rows},
        "by_provider": {prov: count for prov, count in by_provider_rows},
        "average_feedback_rating": round(float(avg_rating), 2) if avg_rating is not None else None,
    }


@router.get("/code-review/history")
def get_code_review_history(
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = list(
        db.scalars(
            select(AIInteractionLog)
            .where(
                AIInteractionLog.user_id == current_user.id,
                AIInteractionLog.action == "code_review",
            )
            .order_by(desc(AIInteractionLog.id))
            .limit(limit)
        ).all()
    )
    return [
        {
            "id": r.id,
            "language": (r.response_payload or {}).get("language", "python"),
            "quality_score": (r.response_payload or {}).get("quality_score", 0),
            "metrics": (r.response_payload or {}).get("metrics", {}),
            "suggestions": (r.response_payload or {}).get("suggestions", []),
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/code-review/trend")
def get_code_review_trend(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = list(
        db.scalars(
            select(AIInteractionLog)
            .where(
                AIInteractionLog.user_id == current_user.id,
                AIInteractionLog.action == "code_review",
            )
            .order_by(AIInteractionLog.id.asc())
        ).all()
    )
    scores = [float((r.response_payload or {}).get("quality_score", 0)) for r in rows]
    if not scores:
        return {"reviews_count": 0, "latest_score": 0.0, "average_score": 0.0, "score_delta": 0.0}
    return {
        "reviews_count": len(scores),
        "latest_score": scores[-1],
        "average_score": round(sum(scores) / len(scores), 2),
        "score_delta": round(scores[-1] - scores[0], 2),
    }


@router.get("/my-interactions")
def list_my_ai_interactions(
    action: str | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(AIInteractionLog).where(AIInteractionLog.user_id == current_user.id)
    if action:
        stmt = stmt.where(AIInteractionLog.action == action.strip())
    rows = list(db.scalars(stmt.order_by(desc(AIInteractionLog.id)).limit(limit)).all())
    return [
        {
            "id": r.id,
            "action": r.action,
            "provider": r.provider,
            "prompt_summary": r.prompt_summary,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/my-summary")
def get_my_ai_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    total_interactions = int(
        db.scalar(select(func.count(AIInteractionLog.id)).where(AIInteractionLog.user_id == current_user.id)) or 0
    )
    action_rows = db.execute(
        select(AIInteractionLog.action, func.count(AIInteractionLog.id))
        .where(AIInteractionLog.user_id == current_user.id)
        .group_by(AIInteractionLog.action)
    ).all()
    provider_rows = db.execute(
        select(AIInteractionLog.provider, func.count(AIInteractionLog.id))
        .where(AIInteractionLog.user_id == current_user.id)
        .group_by(AIInteractionLog.provider)
    ).all()
    ratings_given = int(
        db.scalar(select(func.count(AIFeedbackRating.id)).where(AIFeedbackRating.user_id == current_user.id)) or 0
    )
    return {
        "total_interactions": total_interactions,
        "by_action": {act: int(cnt) for act, cnt in action_rows},
        "by_provider": {prov: int(cnt) for prov, cnt in provider_rows},
        "feedback_ratings_given": ratings_given,
    }
