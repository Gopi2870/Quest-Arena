from datetime import UTC, datetime

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.ai_ext import PromptTemplate
from app.models.user import User, UserRole
from app.services.ai_quota_service import (
    consume_ai_quota,
    create_next_prompt_version,
    get_feedback_summary,
    get_or_create_quota,
)

router = APIRouter(prefix="/ai/v3", tags=["AI Quotas & Prompts"])


class QuotaLimitUpdateRequest(BaseModel):
    daily_limit: int = Field(ge=1, le=10000)


class PromptVersionCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    system_prompt: str = Field(min_length=5, max_length=8000)


@router.get("/quota/my")
def my_ai_quota(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = get_or_create_quota(db, current_user.id)
    return {
        "user_id": q.user_id,
        "daily_limit": q.daily_limit,
        "used_today": q.used_today,
        "remaining": max(0, q.daily_limit - q.used_today),
        "quota_date": q.quota_date,
    }


@router.post("/quota/consume")
def consume_my_ai_quota(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return consume_ai_quota(db, current_user.id)


@router.put("/quota/{user_id}")
def update_user_ai_quota(
    user_id: int,
    payload: QuotaLimitUpdateRequest,
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    q = get_or_create_quota(db, user_id)
    q.daily_limit = payload.daily_limit
    q.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(q)
    return {"user_id": q.user_id, "daily_limit": q.daily_limit, "used_today": q.used_today}


@router.post("/prompts", status_code=status.HTTP_201_CREATED)
def publish_prompt_version(
    payload: PromptVersionCreateRequest,
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    tpl = create_next_prompt_version(db, payload.name, payload.system_prompt)
    return {
        "id": tpl.id,
        "name": tpl.name,
        "version": tpl.version,
        "is_active": tpl.is_active,
    }


@router.get("/prompts")
def list_prompt_versions(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(PromptTemplate).order_by(PromptTemplate.name.asc(), PromptTemplate.version.desc())).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "version": r.version,
            "is_active": r.is_active,
            "system_prompt": r.system_prompt,
        }
        for r in rows
    ]


@router.get("/feedback/summary")
def ai_feedback_summary(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    return get_feedback_summary(db)
