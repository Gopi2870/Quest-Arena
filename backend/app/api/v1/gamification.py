from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, get_optional_user
from app.models.challenge import ChallengeCategory, Submission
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


@router.get("/leaderboard/me")
def get_my_leaderboard_rank(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    total_users = int(db.scalar(select(func.count(User.id)).where(User.is_active.is_(True))) or 1)
    ahead = int(
        db.scalar(
            select(func.count(User.id)).where(
                User.is_active.is_(True),
                (User.xp > current_user.xp) | ((User.xp == current_user.xp) & (User.id < current_user.id)),
            )
        )
        or 0
    )
    rank = ahead + 1
    next_above = db.scalar(
        select(User.xp)
        .where(User.is_active.is_(True), User.xp > current_user.xp)
        .order_by(User.xp.asc())
        .limit(1)
    )
    percentile = round(((total_users - rank + 1) / total_users) * 100.0, 1) if total_users > 0 else 100.0
    return {
        "rank": rank,
        "total_users": total_users,
        "percentile": percentile,
        "xp": current_user.xp,
        "level": current_user.level,
        "xp_to_next_rank": int(next_above - current_user.xp) if next_above is not None else 0,
    }


@router.get("/leaderboard/summary")
def get_leaderboard_summary(db: Session = Depends(get_db)):
    total_users = int(db.scalar(select(func.count(User.id)).where(User.is_active.is_(True))) or 0)
    top_xp = int(db.scalar(select(func.max(User.xp)).where(User.is_active.is_(True))) or 0)
    avg_xp = db.scalar(select(func.avg(User.xp)).where(User.is_active.is_(True)))
    total_badges = int(db.scalar(select(func.count(UserBadge.id))) or 0)
    return {
        "total_active_users": total_users,
        "top_xp": top_xp,
        "average_xp": round(float(avg_xp), 1) if avg_xp is not None else 0.0,
        "total_badges_unlocked": total_badges,
    }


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


@router.get("/leaderboard/category/{category}")
def get_category_leaderboard(
    category: ChallengeCategory,
    limit: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(
            User.id,
            User.username,
            User.level,
            func.count(Submission.id).label("passed_count"),
            func.avg(Submission.score).label("avg_score"),
        )
        .join(Submission, Submission.user_id == User.id)
        .where(Submission.category == category, Submission.passed.is_(True))
        .group_by(User.id, User.username, User.level)
        .order_by(func.count(Submission.id).desc(), func.avg(Submission.score).desc())
        .limit(limit)
    ).all()
    return [
        {
            "rank": idx,
            "user_id": r.id,
            "username": r.username,
            "level": r.level,
            "passed_count": int(r.passed_count),
            "average_score": round(float(r.avg_score or 0.0), 1),
        }
        for idx, r in enumerate(rows, start=1)
    ]


@router.get("/daily-quests")
def get_daily_quests(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    passed_total = (
        db.scalar(
            select(func.count(Submission.id)).where(
                Submission.user_id == current_user.id,
                Submission.passed.is_(True),
            )
        )
        or 0
    )
    multiplier = min(2.0, 1.0 + (current_user.streak_days * 0.1))
    return {
        "streak_days": current_user.streak_days,
        "xp_multiplier": round(multiplier, 1),
        "quests": [
            {"id": "dq1", "title": "Win 1 Challenge", "progress": min(1, int(passed_total)), "target": 1, "reward_xp": 50},
            {"id": "dq2", "title": "Reach 500 XP", "progress": min(500, current_user.xp), "target": 500, "reward_xp": 100},
        ],
    }
