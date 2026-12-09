from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.challenge import ChallengeCategory, Submission
from app.models.gamification import Badge, UserBadge
from app.models.user import User

EXTENDED_BADGES = [
    ("coding_novice", "Code Striker", "Pass your first coding challenge.", "code", 0),
    ("quiz_whiz", "Quiz Tactician", "Pass a quiz or aptitude challenge.", "zap", 0),
    ("streak_warrior", "Streak Warrior", "Maintain a 3+ day winning streak.", "flame", 0),
    ("polymath_3", "Arena Polymath", "Pass challenges in 3+ distinct categories.", "sparkles", 0),
]


def evaluate_extended_badges(db: Session, user: User) -> list[str]:
    """Award category-specific and streak badges based on verified user activity."""
    existing_codes = set(db.scalars(select(Badge.code)).all())
    for code, name, desc, icon, threshold in EXTENDED_BADGES:
        if code not in existing_codes:
            db.add(Badge(code=code, name=name, description=desc, icon=icon, xp_threshold=threshold))
    db.flush()

    badges_by_code = {b.code: b for b in db.scalars(select(Badge)).all()}
    owned_ids = set(db.scalars(select(UserBadge.badge_id).where(UserBadge.user_id == user.id)).all())

    passed_cats = set(
        db.scalars(
            select(Submission.category).where(Submission.user_id == user.id, Submission.passed.is_(True))
        ).all()
    )
    coding_passes = (
        db.scalar(
            select(func.count(Submission.id)).where(
                Submission.user_id == user.id,
                Submission.category == ChallengeCategory.CODING,
                Submission.passed.is_(True),
            )
        )
        or 0
    )

    newly_unlocked: list[str] = []

    def _unlock(code: str) -> None:
        b = badges_by_code.get(code)
        if b and b.id not in owned_ids:
            db.add(UserBadge(user_id=user.id, badge_id=b.id))
            owned_ids.add(b.id)
            newly_unlocked.append(code)

    if coding_passes >= 1:
        _unlock("coding_novice")
    if ChallengeCategory.QUIZ in passed_cats or ChallengeCategory.APTITUDE in passed_cats:
        _unlock("quiz_whiz")
    if user.streak_days >= 3:
        _unlock("streak_warrior")
    if len(passed_cats) >= 3:
        _unlock("polymath_3")

    db.flush()
    return newly_unlocked
