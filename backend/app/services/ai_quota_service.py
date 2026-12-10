from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError
from app.models.ai_ext import AIFeedbackRating, PromptTemplate
from app.models.assessment_v34 import AIUsageQuota


def _today_str() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%d")


def get_or_create_quota(db: Session, user_id: int, default_daily_limit: int = 50) -> AIUsageQuota:
    today = _today_str()
    quota = db.scalar(select(AIUsageQuota).where(AIUsageQuota.user_id == user_id))
    if not quota:
        quota = AIUsageQuota(
            user_id=user_id,
            daily_limit=default_daily_limit,
            used_today=0,
            quota_date=today,
        )
        db.add(quota)
        db.commit()
        db.refresh(quota)
    elif quota.quota_date != today:
        quota.quota_date = today
        quota.used_today = 0
        quota.updated_at = datetime.now(UTC)
        db.commit()
        db.refresh(quota)
    return quota


def consume_ai_quota(db: Session, user_id: int) -> dict:
    quota = get_or_create_quota(db, user_id)
    if quota.used_today >= quota.daily_limit:
        raise ForbiddenError(f"Daily AI request quota ({quota.daily_limit}) exhausted")
    quota.used_today += 1
    quota.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(quota)
    return {
        "user_id": quota.user_id,
        "daily_limit": quota.daily_limit,
        "used_today": quota.used_today,
        "remaining": max(0, quota.daily_limit - quota.used_today),
        "quota_date": quota.quota_date,
    }


def create_next_prompt_version(db: Session, name: str, system_prompt: str) -> PromptTemplate:
    max_ver = db.scalar(select(func.coalesce(func.max(PromptTemplate.version), 0)).where(PromptTemplate.name == name)) or 0
    # Deactivate prior versions
    priors = db.scalars(select(PromptTemplate).where(PromptTemplate.name == name, PromptTemplate.is_active.is_(True))).all()
    for p in priors:
        p.is_active = False

    tpl = PromptTemplate(name=name, version=int(max_ver) + 1, system_prompt=system_prompt, is_active=True)
    db.add(tpl)
    db.commit()
    db.refresh(tpl)
    return tpl


def get_feedback_summary(db: Session) -> dict:
    total = db.scalar(select(func.count(AIFeedbackRating.id))) or 0
    avg_rating = db.scalar(select(func.avg(AIFeedbackRating.rating))) or 0.0
    helpful_count = (
        db.scalar(select(func.count(AIFeedbackRating.id)).where(AIFeedbackRating.helpful.is_(True))) or 0
    )
    return {
        "total_ratings": int(total),
        "average_rating": round(float(avg_rating), 2),
        "helpful_percent": round((helpful_count / total) * 100.0, 2) if total else 0.0,
    }
