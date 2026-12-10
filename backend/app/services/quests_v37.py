from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import transactional
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, QuestArenaError
from app.models.gamification import XPTransaction
from app.models.quests_v37 import QuestDefinition, UserQuestProgress
from app.models.user import User

MAX_HOURLY_QUEST_XP = 2000


def current_period_key(cadence: str, now: datetime | None = None) -> str:
    dt = now or datetime.now(UTC)
    if cadence == "weekly":
        iso = dt.isocalendar()
        return f"{iso.year}-W{iso.week:02d}"
    if cadence == "seasonal":
        quarter = (dt.month - 1) // 3 + 1
        return f"{dt.year}-S{quarter}"
    return dt.strftime("%Y-%m-%d")


def check_xp_velocity_guard(db: Session, user_id: int, proposed_xp: int) -> None:
    """Prevent scripted XP farming above MAX_HOURLY_QUEST_XP within 1 hour."""
    cutoff = datetime.now(UTC) - timedelta(hours=1)
    recent_xp = (
        db.scalar(
            select(func.coalesce(func.sum(XPTransaction.amount), 0)).where(
                XPTransaction.user_id == user_id,
                XPTransaction.amount > 0,
                XPTransaction.created_at >= cutoff,
            )
        )
        or 0
    )
    if int(recent_xp) + proposed_xp > MAX_HOURLY_QUEST_XP:
        raise ForbiddenError("Hourly XP velocity limit reached; try again later")


def record_quest_progress(db: Session, user_id: int, quest_id: int, increment: int = 1) -> UserQuestProgress:
    quest = db.get(QuestDefinition, quest_id)
    if not quest or not quest.is_active:
        raise NotFoundError("Quest not found or inactive")
    period = current_period_key(quest.cadence)
    progress = db.scalar(
        select(UserQuestProgress).where(
            UserQuestProgress.user_id == user_id,
            UserQuestProgress.quest_id == quest_id,
            UserQuestProgress.period_key == period,
        )
    )
    if not progress:
        progress = UserQuestProgress(
            user_id=user_id,
            quest_id=quest_id,
            period_key=period,
            progress_count=0,
            completed=False,
            claimed=False,
        )
        db.add(progress)
    progress.progress_count = min(quest.target_count, (progress.progress_count or 0) + max(1, increment))
    if progress.progress_count >= quest.target_count:
        progress.completed = True
    db.commit()
    db.refresh(progress)
    return progress


def claim_quest_reward(db: Session, user: User, quest_id: int) -> dict:
    quest = db.get(QuestDefinition, quest_id)
    if not quest or not quest.is_active:
        raise NotFoundError("Quest not found")
    period = current_period_key(quest.cadence)
    progress = db.scalar(
        select(UserQuestProgress).where(
            UserQuestProgress.user_id == user.id,
            UserQuestProgress.quest_id == quest_id,
            UserQuestProgress.period_key == period,
        )
    )
    if not progress or not progress.completed:
        raise QuestArenaError("Quest is not yet completed for this period", status_code=422)
    if progress.claimed:
        raise ConflictError("Quest reward already claimed for this period")

    check_xp_velocity_guard(db, user.id, quest.xp_reward)
    ref_key = f"quest:{quest.id}:{period}:u{user.id}"

    with transactional(db):
        progress.claimed = True
        progress.claimed_at = datetime.now(UTC)
        db.add(
            XPTransaction(
                user_id=user.id,
                amount=quest.xp_reward,
                reason=f"quest:{quest.code}",
                reference_key=ref_key,
            )
        )
        user.xp += quest.xp_reward
        user.level = max(1, 1 + user.xp // 500)

    return {
        "quest_id": quest.id,
        "period_key": period,
        "xp_awarded": quest.xp_reward,
        "total_xp": user.xp,
        "level": user.level,
    }
