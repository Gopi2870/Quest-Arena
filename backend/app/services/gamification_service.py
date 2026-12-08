from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.gamification import Badge, UserBadge, XPTransaction
from app.models.user import User

DEFAULT_BADGES = [
    ("first_victory", "First Victory", "Complete your first QuestArena challenge.", "trophy", 50),
    ("rising_star", "Rising Star", "Reach 500 total XP.", "star", 500),
    ("arena_master", "Arena Master", "Reach 1,500 total XP.", "crown", 1500),
]


def ensure_default_badges(db: Session) -> None:
    existing_codes = set(db.scalars(select(Badge.code)).all())
    added = False
    for code, name, desc, icon, threshold in DEFAULT_BADGES:
        if code not in existing_codes:
            db.add(Badge(code=code, name=name, description=desc, icon=icon, xp_threshold=threshold))
            added = True
    if added:
        db.flush()


def award_xp(db: Session, user_id: int, amount: int, reason: str, reference_key: str) -> XPTransaction | None:
    """Idempotently award XP to a user; returns None if reference_key already exists."""
    if amount <= 0:
        return None

    existing = db.scalar(select(XPTransaction).where(XPTransaction.reference_key == reference_key))
    if existing:
        return None

    user = db.get(User, user_id)
    if not user:
        return None

    tx = XPTransaction(user_id=user_id, amount=amount, reason=reason, reference_key=reference_key)
    db.add(tx)

    user.xp += amount
    user.level = 1 + (user.xp // 500)
    user.streak_days = max(1, user.streak_days + 1)
    db.add(user)
    db.flush()

    ensure_default_badges(db)
    badges = list(db.scalars(select(Badge)).all())
    owned_ids = set(db.scalars(select(UserBadge.badge_id).where(UserBadge.user_id == user_id)).all())
    for badge in badges:
        if badge.id not in owned_ids and user.xp >= badge.xp_threshold:
            db.add(UserBadge(user_id=user_id, badge_id=badge.id))

    db.flush()
    return tx
