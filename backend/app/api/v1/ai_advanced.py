from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.ai_ext import AIFeedbackRating, AIMentorMessage, LearningPath, PromptTemplate
from app.models.ai_log import AIInteractionLog
from app.models.user import User, UserRole
from app.services.ml_intelligence import (
    analyze_skill_gaps,
    build_learning_path_steps,
    compute_adaptive_difficulty,
    explain_code,
    generate_challenge_draft,
    generate_mentor_reply,
    predict_performance,
)

router = APIRouter(prefix="/ai", tags=["Advanced AI & ML"])


class ExplainCodeRequest(BaseModel):
    code: str = Field(min_length=1, max_length=15000)
    language: str = "python"


class GenerateChallengeRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=120)
    category: str = "coding"
    difficulty: str = "medium"


class LearningPathCreate(BaseModel):
    goal: str = Field(min_length=3, max_length=200)
    target_category: str = "coding"


class LearningPathOut(BaseModel):
    id: int
    goal: str
    target_category: str
    steps: list
    progress_percent: int
    created_at: datetime

    model_config = {"from_attributes": True}


class CompleteStepRequest(BaseModel):
    step_index: int = Field(ge=0, le=50)


class MentorChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class MentorMessageOut(BaseModel):
    id: int
    role: str
    content: str
    provider: str
    created_at: datetime

    model_config = {"from_attributes": True}


class PromptCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    system_prompt: str = Field(min_length=5)


class PromptOut(BaseModel):
    id: int
    name: str
    version: int
    system_prompt: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class RatingCreate(BaseModel):
    interaction_id: int
    rating: int = Field(ge=1, le=5)
    helpful: bool = True
    notes: str = ""


@router.get("/skill-gaps")
def get_skill_gaps(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return analyze_skill_gaps(db, current_user)


@router.get("/adaptive-difficulty")
def get_adaptive_difficulty(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return compute_adaptive_difficulty(db, current_user)


@router.get("/predict-performance")
def get_performance_prediction(
    category: str = Query(default="coding"),
    difficulty: str = Query(default="medium"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return predict_performance(db, current_user, category, difficulty)


@router.post("/explain-code")
def post_explain_code(
    payload: ExplainCodeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    res = explain_code(payload.code, payload.language)
    db.add(
        AIInteractionLog(
            user_id=current_user.id,
            action="explain_code",
            provider=res["provider"],
            prompt_summary=payload.code[:120],
            response_payload=res,
        )
    )
    db.commit()
    return res


@router.post("/generate-challenge")
def post_generate_challenge(
    payload: GenerateChallengeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    res = generate_challenge_draft(payload.topic, payload.category, payload.difficulty)
    db.add(
        AIInteractionLog(
            user_id=current_user.id,
            action="generate_challenge",
            provider=res["provider"],
            prompt_summary=f"{payload.topic} ({payload.category})",
            response_payload=res,
        )
    )
    db.commit()
    return res


@router.get("/learning-paths", response_model=list[LearningPathOut])
def list_learning_paths(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = (
        select(LearningPath)
        .where(LearningPath.user_id == current_user.id)
        .order_by(LearningPath.created_at.desc())
    )
    return list(db.scalars(stmt).all())


@router.post("/learning-paths", response_model=LearningPathOut, status_code=status.HTTP_201_CREATED)
def create_learning_path(
    payload: LearningPathCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lp = LearningPath(
        user_id=current_user.id,
        goal=payload.goal,
        target_category=payload.target_category,
        steps=build_learning_path_steps(payload.target_category, payload.goal),
    )
    db.add(lp)
    db.commit()
    db.refresh(lp)
    return lp


@router.post("/learning-paths/{path_id}/complete-step", response_model=LearningPathOut)
def complete_learning_path_step(
    path_id: int,
    payload: CompleteStepRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lp = db.get(LearningPath, path_id)
    if not lp or lp.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning path not found")
    steps = [dict(s) if isinstance(s, dict) else {"title": str(s)} for s in (lp.steps or [])]
    if payload.step_index >= len(steps):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Step index out of range")
    steps[payload.step_index]["completed"] = True
    done_count = sum(1 for s in steps if s.get("completed"))
    lp.steps = steps
    lp.progress_percent = int(round((done_count / len(steps)) * 100)) if steps else 0
    db.add(lp)
    db.commit()
    db.refresh(lp)
    return lp


@router.delete("/learning-paths/{path_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_learning_path(
    path_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lp = db.get(LearningPath, path_id)
    if not lp or lp.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning path not found")
    db.delete(lp)
    db.commit()


@router.get("/mentor/history", response_model=list[MentorMessageOut])
def get_mentor_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = (
        select(AIMentorMessage)
        .where(AIMentorMessage.user_id == current_user.id)
        .order_by(AIMentorMessage.created_at.asc())
        .limit(50)
    )
    return list(db.scalars(stmt).all())


@router.post("/mentor/chat", response_model=MentorMessageOut, status_code=status.HTTP_201_CREATED)
def chat_with_mentor(
    payload: MentorChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.add(AIMentorMessage(user_id=current_user.id, role="user", content=payload.message, provider="user"))
    provider, reply_text = generate_mentor_reply(db, current_user, payload.message)
    assistant_msg = AIMentorMessage(
        user_id=current_user.id,
        role="assistant",
        content=reply_text,
        provider=provider,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)
    return assistant_msg


@router.delete("/mentor/history")
def clear_mentor_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    res = db.execute(delete(AIMentorMessage).where(AIMentorMessage.user_id == current_user.id))
    db.commit()
    return {"deleted": int(res.rowcount or 0)}


@router.get("/prompts", response_model=list[PromptOut])
def list_prompts(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(PromptTemplate).order_by(PromptTemplate.name, PromptTemplate.version.desc())).all())


@router.post("/prompts", response_model=PromptOut, status_code=status.HTTP_201_CREATED)
def create_prompt_version(
    payload: PromptCreate,
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.ORG_ADMIN)),
    db: Session = Depends(get_db),
):
    latest = db.scalar(
        select(func.max(PromptTemplate.version)).where(PromptTemplate.name == payload.name)
    ) or 0
    prompt = PromptTemplate(name=payload.name, version=latest + 1, system_prompt=payload.system_prompt)
    db.add(prompt)
    db.commit()
    db.refresh(prompt)
    return prompt


@router.post("/ratings", status_code=status.HTTP_201_CREATED)
def rate_ai_response(
    payload: RatingCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    log = db.get(AIInteractionLog, payload.interaction_id)
    if not log:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="AI interaction not found")
    rating = AIFeedbackRating(
        interaction_id=payload.interaction_id,
        user_id=current_user.id,
        rating=payload.rating,
        helpful=payload.helpful,
        notes=payload.notes,
    )
    db.add(rating)
    db.commit()
    return {"status": "recorded", "rating": payload.rating}


@router.get("/monitoring")
def get_ai_monitoring(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    total_requests = db.scalar(select(func.count(AIInteractionLog.id))) or 0
    total_ratings = db.scalar(select(func.count(AIFeedbackRating.id))) or 0
    avg_rating = db.scalar(select(func.avg(AIFeedbackRating.rating))) or 0.0
    return {
        "total_ai_requests": int(total_requests),
        "total_ratings": int(total_ratings),
        "average_rating": round(float(avg_rating), 2),
    }
