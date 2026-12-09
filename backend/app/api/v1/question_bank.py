from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.challenge import Challenge
from app.models.question_bank import QuestionBankItem
from app.models.user import User, UserRole

router = APIRouter(prefix="/question-bank", tags=["Question Bank"])


class QuestionCreate(BaseModel):
    category: str = "quiz"
    difficulty: str = "medium"
    topic: str = Field(min_length=2, max_length=100)
    prompt: str = Field(min_length=5)
    question_type: str = "single"
    options: list[str] = Field(default_factory=list)
    correct_answer: str = ""
    explanation: str = ""


class QuestionOut(BaseModel):
    id: int
    author_id: int
    category: str
    difficulty: str
    topic: str
    prompt: str
    question_type: str
    options: list[str]
    explanation: str
    usage_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("", response_model=list[QuestionOut])
def list_questions(
    category: str | None = None,
    topic: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = select(QuestionBankItem)
    if category:
        stmt = stmt.where(QuestionBankItem.category == category)
    if topic:
        stmt = stmt.where(QuestionBankItem.topic.ilike(f"%{topic.strip()}%"))
    return list(db.scalars(stmt.order_by(QuestionBankItem.created_at.desc()).limit(limit)).all())


@router.post("", response_model=QuestionOut, status_code=status.HTTP_201_CREATED)
def create_question(
    payload: QuestionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = QuestionBankItem(
        author_id=current_user.id,
        category=payload.category,
        difficulty=payload.difficulty,
        topic=payload.topic,
        prompt=payload.prompt,
        question_type=payload.question_type,
        options=payload.options,
        correct_answer=payload.correct_answer,
        explanation=payload.explanation,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.post("/{item_id}/clone-to-challenge/{challenge_id}")
def clone_question_to_challenge(
    item_id: int,
    challenge_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.get(QuestionBankItem, item_id)
    ch = db.get(Challenge, challenge_id)
    if not item or not ch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question or challenge not found")
    if ch.creator_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to modify challenge")

    config = dict(ch.config or {})
    questions = list(config.get("questions") or [])
    questions.append(
        {
            "id": f"qb_{item.id}_{len(questions) + 1}",
            "type": item.question_type,
            "prompt": item.prompt,
            "options": item.options,
            "correct_answer": item.correct_answer,
            "points": 10,
            "explanation": item.explanation,
        }
    )
    config["questions"] = questions
    ch.config = config
    item.usage_count += 1
    db.add(ch)
    db.add(item)
    db.commit()
    return {"challenge_id": ch.id, "total_questions": len(questions)}
