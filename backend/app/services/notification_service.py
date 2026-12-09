from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.notification import Notification, NotificationCategory, NotificationPreference


def get_or_create_preferences(db: Session, user_id: int) -> NotificationPreference:
    prefs = db.scalar(select(NotificationPreference).where(NotificationPreference.user_id == user_id))
    if not prefs:
        prefs = NotificationPreference(user_id=user_id)
        db.add(prefs)
        db.flush()
    return prefs


def create_notification(
    db: Session,
    *,
    user_id: int,
    category: NotificationCategory,
    title: str,
    message: str,
    link: str = "",
) -> Notification | None:
    """Create an in-app notification respecting user category preferences."""
    prefs = get_or_create_preferences(db, user_id)
    if category == NotificationCategory.XP_EARNED and not prefs.xp_alerts:
        return None
    if category == NotificationCategory.TOURNAMENT_UPDATE and not prefs.tournament_alerts:
        return None
    if category == NotificationCategory.REVIEW_RECEIVED and not prefs.review_alerts:
        return None

    notif = Notification(
        user_id=user_id,
        category=category,
        title=title,
        message=message,
        link=link,
    )
    db.add(notif)
    db.flush()
    return notif
