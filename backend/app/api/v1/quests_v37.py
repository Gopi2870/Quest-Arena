from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.quests_v37 import QuestDefinition, UserQuestProgress
from app.models.user import User, UserRole
from app.services.quests_v37 import claim_quest_reward, current_period_key, record_quest_progress

router = APIRouter(prefix="/gamification/v2", tags=["Gamification Quests v2"])


class QuestCreateRequest(BaseModel):
    code: str = Field(min_length=3, max_length=80)
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(default="", max_length=500)
    cadence: str = Field(default="daily", pattern="^(daily|weekly|seasonal)$")
    target_count: int = Field(default=1, ge=1, le=100)
    xp_reward: int = Field(default=50, ge=5, le=1500)


class QuestProgressRequest(BaseModel):
    increment: int = Field(default=1, ge=1, le=20)


@router.post("/quests", status_code=status.HTTP_201_CREATED)
def create_quest(
    payload: QuestCreateRequest,
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    q = QuestDefinition(**payload.model_dump())
    db.add(q)
    db.commit()
    db.refresh(q)
    return {
        "id": q.id,
        "code": q.code,
        "title": q.title,
        "cadence": q.cadence,
        "target_count": q.target_count,
        "xp_reward": q.xp_reward,
    }


@router.get("/quests/my")
def list_my_quests(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    quests = db.scalars(
        select(QuestDefinition).where(QuestDefinition.is_active.is_(True)).order_by(QuestDefinition.id.asc())
    ).all()
    items = []
    for q in quests:
        period = current_period_key(q.cadence)
        prog = db.scalar(
            select(UserQuestProgress).where(
                UserQuestProgress.user_id == current_user.id,
                UserQuestProgress.quest_id == q.id,
                UserQuestProgress.period_key == period,
            )
        )
        items.append(
            {
                "id": q.id,
                "code": q.code,
                "title": q.title,
                "cadence": q.cadence,
                "period_key": period,
                "target_count": q.target_count,
                "xp_reward": q.xp_reward,
                "progress_count": prog.progress_count if prog else 0,
                "completed": prog.completed if prog else False,
                "claimed": prog.claimed if prog else False,
            }
        )
    return items


@router.post("/quests/{quest_id}/progress")
def advance_quest_progress(
    quest_id: int,
    payload: QuestProgressRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prog = record_quest_progress(db, current_user.id, quest_id, increment=payload.increment)
    return {
        "quest_id": prog.quest_id,
        "period_key": prog.period_key,
        "progress_count": prog.progress_count,
        "completed": prog.completed,
        "claimed": prog.claimed,
    }


@router.post("/quests/{quest_id}/claim")
def claim_quest(
    quest_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return claim_quest_reward(db, current_user, quest_id)


@router.get("/rewards/analytics")
def quest_reward_analytics(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    total_quests = db.scalar(select(func.count(QuestDefinition.id))) or 0
    total_claims = (
        db.scalar(select(func.count(UserQuestProgress.id)).where(UserQuestProgress.claimed.is_(True))) or 0
    )
    return {
        "total_quests": int(total_quests),
        "total_claims": int(total_claims),
    }
