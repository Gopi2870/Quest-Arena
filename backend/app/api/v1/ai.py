from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.ai_log import AIInteractionLog
from app.models.user import User
from app.services.ai_service import generate_feedback, generate_quiz_questions, recommend_challenges

router = APIRouter(prefix="/ai", tags=["AI Intelligence"])


class AIFeedbackRequest(BaseModel):
    category: str = "coding"
    challenge_prompt: str = Field(min_length=3, max_length=2000)
    submission_text: str = Field(min_length=1, max_length=10000)


class AIQuizGenRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=120)
    difficulty: str = "medium"
    count: int = Field(default=3, ge=1, le=10)


class AIHistoryOut(BaseModel):
    id: int
    action: str
    provider: str
    prompt_summary: str
    response_payload: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("/recommendations")
def get_recommendations(
    limit: int = Query(default=5, ge=1, le=20),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    recs = recommend_challenges(db, current_user, limit=limit)
    return {"user_id": current_user.id, "recommendations": recs}


@router.post("/feedback")
def request_ai_feedback(
    payload: AIFeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = generate_feedback(payload.category, payload.challenge_prompt, payload.submission_text)
    log = AIInteractionLog(
        user_id=current_user.id,
        action="feedback",
        provider=result["provider"],
        prompt_summary=payload.challenge_prompt[:200],
        response_payload=result,
    )
    db.add(log)
    db.commit()
    return result


@router.post("/generate-quiz")
def generate_quiz(
    payload: AIQuizGenRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = generate_quiz_questions(payload.topic, payload.difficulty, payload.count)
    log = AIInteractionLog(
        user_id=current_user.id,
        action="generate_quiz",
        provider=result["provider"],
        prompt_summary=f"{payload.topic} ({payload.difficulty}, n={payload.count})",
        response_payload=result,
    )
    db.add(log)
    db.commit()
    return result


@router.get("/history", response_model=list[AIHistoryOut])
def get_ai_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(AIInteractionLog)
        .where(AIInteractionLog.user_id == current_user.id)
        .order_by(AIInteractionLog.created_at.desc())
        .limit(25)
    )
    return list(db.scalars(stmt).all())
