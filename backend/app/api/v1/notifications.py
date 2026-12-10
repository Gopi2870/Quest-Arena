from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.notification import Notification, NotificationCategory
from app.models.user import User
from app.services.notification_service import get_or_create_preferences

router = APIRouter(prefix="/notifications", tags=["Notifications"])


class NotificationOut(BaseModel):
    id: int
    category: NotificationCategory
    title: str
    message: str
    link: str
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationFeedOut(BaseModel):
    unread_count: int
    items: list[NotificationOut]


class NotificationPrefOut(BaseModel):
    email_enabled: bool
    xp_alerts: bool
    tournament_alerts: bool
    review_alerts: bool
    marketing_emails: bool

    model_config = {"from_attributes": True}


class NotificationPrefUpdate(BaseModel):
    email_enabled: bool | None = None
    xp_alerts: bool | None = None
    tournament_alerts: bool | None = None
    review_alerts: bool | None = None
    marketing_emails: bool | None = None


@router.get("", response_model=NotificationFeedOut)
def list_notifications(
    unread_only: bool = Query(default=False),
    category: NotificationCategory | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Notification).where(Notification.user_id == current_user.id)
    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))
    if category is not None:
        stmt = stmt.where(Notification.category == category)
    items = list(db.scalars(stmt.order_by(Notification.created_at.desc()).limit(limit)).all())
    unread_count = (
        db.scalar(
            select(func.count(Notification.id)).where(
                Notification.user_id == current_user.id,
                Notification.is_read.is_(False),
            )
        )
        or 0
    )
    return NotificationFeedOut(unread_count=int(unread_count), items=items)


@router.get("/unread-summary")
def get_unread_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(Notification.category, func.count(Notification.id))
        .where(Notification.user_id == current_user.id, Notification.is_read.is_(False))
        .group_by(Notification.category)
    ).all()
    by_category = {cat.value: int(cnt) for cat, cnt in rows}
    return {"total_unread": sum(by_category.values()), "by_category": by_category}


@router.get("/digest")
def get_notification_digest(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(Notification.category, Notification.is_read, func.count(Notification.id))
        .where(Notification.user_id == current_user.id)
        .group_by(Notification.category, Notification.is_read)
    ).all()
    by_category_total: dict[str, int] = {}
    unread_count = 0
    total_count = 0
    for cat, is_read, cnt in rows:
        c = int(cnt)
        total_count += c
        by_category_total[cat.value] = by_category_total.get(cat.value, 0) + c
        if not is_read:
            unread_count += c

    latest_unread = list(
        db.scalars(
            select(Notification)
            .where(Notification.user_id == current_user.id, Notification.is_read.is_(False))
            .order_by(Notification.created_at.desc())
            .limit(5)
        ).all()
    )
    return {
        "total_count": total_count,
        "unread_count": unread_count,
        "read_count": total_count - unread_count,
        "by_category_total": by_category_total,
        "latest_unread": [NotificationOut.model_validate(n) for n in latest_unread],
    }


@router.delete("/clear-read")
def clear_read_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    res = db.execute(
        delete(Notification).where(
            Notification.user_id == current_user.id,
            Notification.is_read.is_(True),
        )
    )
    db.commit()
    return {"status": "cleared", "deleted": int(res.rowcount or 0)}


@router.post("/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = db.get(Notification, notification_id)
    if not notif or notif.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    notif.is_read = True
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return notif


@router.post("/read-all")
def mark_all_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.execute(
        update(Notification)
        .where(Notification.user_id == current_user.id, Notification.is_read.is_(False))
        .values(is_read=True)
    )
    db.commit()
    return {"status": "ok"}


@router.post("/read-category/{category}")
def mark_category_read(
    category: NotificationCategory,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    res = db.execute(
        update(Notification)
        .where(
            Notification.user_id == current_user.id,
            Notification.category == category,
            Notification.is_read.is_(False),
        )
        .values(is_read=True)
    )
    db.commit()
    return {"status": "ok", "updated": int(res.rowcount or 0)}


@router.delete("/{notification_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_notification(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = db.get(Notification, notification_id)
    if not notif or notif.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    db.delete(notif)
    db.commit()


@router.get("/preferences", response_model=NotificationPrefOut)
def get_preferences(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    prefs = get_or_create_preferences(db, current_user.id)
    db.commit()
    return prefs


@router.put("/preferences", response_model=NotificationPrefOut)
def update_preferences(
    payload: NotificationPrefUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prefs = get_or_create_preferences(db, current_user.id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(prefs, field, value)
    db.add(prefs)
    db.commit()
    db.refresh(prefs)
    return prefs
