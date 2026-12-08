from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, get_optional_user
from app.models.gamification import Badge, UserBadge, XPTransaction
from app.models.user import User
from app.services.gamification_service import ensure_default_badges

router = APIRouter(prefix="/gamification", tags=["Gamification"])


class LeaderboardEntry(BaseModel):
    rank: int
    user_id: int
    username: str
    full_name: str
    xp: int
    level: int
    streak_days: int
    badges_count: int


class XPTransactionOut(BaseModel):
    id: int
    amount: int
    reason: str
    reference_key: str
    created_at: datetime

    model_config = {"from_attributes": True}


class BadgeOut(BaseModel):
    id: int
    code: str
    name: str
    description: str
    icon: str
    xp_threshold: int
    unlocked: bool = False


@router.get("/leaderboard", response_model=list[LeaderboardEntry])
def get_leaderboard(
    limit: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
):
    users = list(
        db.scalars(select(User).where(User.is_active.is_(True)).order_by(User.xp.desc(), User.id.asc()).limit(limit)).all()
    )
    badge_counts = dict(
        db.execute(select(UserBadge.user_id, func.count(UserBadge.id)).group_by(UserBadge.user_id)).all()
    )
    return [
        LeaderboardEntry(
            rank=idx,
            user_id=u.id,
            username=u.username,
            full_name=u.full_name,
            xp=u.xp,
            level=u.level,
            streak_days=u.streak_days,
            badges_count=int(badge_counts.get(u.id, 0)),
        )
        for idx, u in enumerate(users, start=1)
    ]


@router.get("/me/xp-history", response_model=list[XPTransactionOut])
def get_my_xp_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(XPTransaction)
        .where(XPTransaction.user_id == current_user.id)
        .order_by(XPTransaction.created_at.desc())
    )
    return list(db.scalars(stmt).all())


@router.get("/badges", response_model=list[BadgeOut])
def list_badges(
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    ensure_default_badges(db)
    db.commit()
    badges = list(db.scalars(select(Badge).order_by(Badge.xp_threshold.asc())).all())
    owned = (
        set(db.scalars(select(UserBadge.badge_id).where(UserBadge.user_id == current_user.id)).all())
        if current_user
        else set()
    )
    return [
        BadgeOut(
            id=b.id,
            code=b.code,
            name=b.name,
            description=b.description,
            icon=b.icon,
            xp_threshold=b.xp_threshold,
            unlocked=b.id in owned,
        )
        for b in badges
    ]
