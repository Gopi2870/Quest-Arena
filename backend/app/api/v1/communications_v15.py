from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.messaging import DirectMessage, ScheduledReminder
from app.models.notification import NotificationCategory
from app.models.user import User
from app.services.notification_service import create_notification

router = APIRouter(prefix="/communications", tags=["Notifications & Communication"])


class DirectMessageCreateRequest(BaseModel):
    recipient_username: str = Field(min_length=2, max_length=64)
    subject: str = Field(default="", max_length=160)
    body: str = Field(min_length=1, max_length=4000)


class ReminderCreateRequest(BaseModel):
    reminder_type: str = Field(default="tournament", pattern="^(tournament|challenge_deadline)$")
    reference_id: int
    title: str = Field(min_length=3, max_length=200)
    remind_at: datetime


@router.post("/messages", status_code=status.HTTP_201_CREATED)
def send_direct_message(
    payload: DirectMessageCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    recipient = db.scalar(select(User).where(User.username == payload.recipient_username.strip()))
    if not recipient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipient user not found")
    if recipient.id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot send a message to yourself")

    msg = DirectMessage(
        sender_id=current_user.id,
        recipient_id=recipient.id,
        subject=payload.subject.strip(),
        body=payload.body.strip(),
    )
    db.add(msg)
    create_notification(
        db,
        user_id=recipient.id,
        category=NotificationCategory.SYSTEM,
        title=f"Message from @{current_user.username}",
        message=payload.subject.strip() or payload.body.strip()[:120],
    )
    db.commit()
    db.refresh(msg)
    return {
        "id": msg.id,
        "sender_id": msg.sender_id,
        "recipient_id": msg.recipient_id,
        "subject": msg.subject,
        "body": msg.body,
        "is_read": msg.is_read,
        "created_at": msg.created_at.isoformat(),
    }


@router.get("/messages/inbox")
def get_inbox(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(DirectMessage, User.username)
        .join(User, User.id == DirectMessage.sender_id)
        .where(DirectMessage.recipient_id == current_user.id)
        .order_by(desc(DirectMessage.created_at))
        .limit(50)
    ).all()
    return [
        {
            "id": m.id,
            "sender_id": m.sender_id,
            "sender_username": uname,
            "subject": m.subject,
            "body": m.body,
            "is_read": m.is_read,
            "created_at": m.created_at.isoformat(),
        }
        for m, uname in rows
    ]


@router.post("/messages/{message_id}/read")
def mark_direct_message_read(
    message_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    msg = db.get(DirectMessage, message_id)
    if not msg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")
    if msg.recipient_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    msg.is_read = True
    db.add(msg)
    db.commit()
    return {"id": msg.id, "is_read": True}


@router.post("/reminders", status_code=status.HTTP_201_CREATED)
def schedule_reminder(
    payload: ReminderCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rem = ScheduledReminder(
        user_id=current_user.id,
        reminder_type=payload.reminder_type,
        reference_id=payload.reference_id,
        title=payload.title.strip(),
        remind_at=payload.remind_at if payload.remind_at.tzinfo else payload.remind_at.replace(tzinfo=UTC),
    )
    db.add(rem)
    db.commit()
    db.refresh(rem)
    return {
        "id": rem.id,
        "reminder_type": rem.reminder_type,
        "reference_id": rem.reference_id,
        "title": rem.title,
        "remind_at": rem.remind_at.isoformat(),
        "sent": rem.sent,
    }


@router.get("/reminders/my")
def list_my_reminders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(ScheduledReminder)
        .where(ScheduledReminder.user_id == current_user.id)
        .order_by(ScheduledReminder.remind_at.asc())
    ).all()
    return [
        {
            "id": r.id,
            "reminder_type": r.reminder_type,
            "reference_id": r.reference_id,
            "title": r.title,
            "remind_at": r.remind_at.isoformat(),
            "sent": r.sent,
        }
        for r in rows
    ]


@router.post("/reminders/dispatch")
def dispatch_due_reminders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(UTC)
    due = db.scalars(
        select(ScheduledReminder).where(
            ScheduledReminder.user_id == current_user.id,
            ScheduledReminder.sent.is_(False),
            ScheduledReminder.remind_at <= now,
        )
    ).all()
    dispatched_ids = []
    for r in due:
        r.sent = True
        db.add(r)
        create_notification(
            db,
            user_id=r.user_id,
            category=(
                NotificationCategory.TOURNAMENT_UPDATE
                if r.reminder_type == "tournament"
                else NotificationCategory.SYSTEM
            ),
            title=f"Reminder: {r.title}",
            message=f"Upcoming {r.reminder_type.replace('_', ' ')} (#{r.reference_id}).",
        )
        dispatched_ids.append(r.id)
    db.commit()
    return {"dispatched_count": len(dispatched_ids), "dispatched_ids": dispatched_ids}
