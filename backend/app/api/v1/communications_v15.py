from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, or_, select, update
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


@router.get("/messages/sent")
def get_sent_messages(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(DirectMessage, User.username)
        .join(User, User.id == DirectMessage.recipient_id)
        .where(DirectMessage.sender_id == current_user.id)
        .order_by(desc(DirectMessage.created_at))
        .limit(50)
    ).all()
    return [
        {
            "id": m.id,
            "recipient_id": m.recipient_id,
            "recipient_username": uname,
            "subject": m.subject,
            "body": m.body,
            "is_read": m.is_read,
            "created_at": m.created_at.isoformat(),
        }
        for m, uname in rows
    ]


@router.get("/conversations")
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    messages = list(
        db.scalars(
            select(DirectMessage)
            .where(
                or_(
                    DirectMessage.sender_id == current_user.id,
                    DirectMessage.recipient_id == current_user.id,
                )
            )
            .order_by(desc(DirectMessage.created_at))
            .limit(200)
        ).all()
    )
    threads: dict[int, dict] = {}
    peer_ids: set[int] = set()
    for m in messages:
        peer_id = m.recipient_id if m.sender_id == current_user.id else m.sender_id
        peer_ids.add(peer_id)
        if peer_id not in threads:
            threads[peer_id] = {
                "peer_id": peer_id,
                "last_message": m.body[:120],
                "last_message_at": m.created_at.isoformat(),
                "unread_count": 0,
            }
        if m.recipient_id == current_user.id and not m.is_read:
            threads[peer_id]["unread_count"] += 1
    usernames = (
        dict(db.execute(select(User.id, User.username).where(User.id.in_(peer_ids))).all())
        if peer_ids
        else {}
    )
    return [
        {"peer_username": usernames.get(pid, f"user-{pid}"), **info}
        for pid, info in threads.items()
    ]


@router.get("/conversations/{peer_username}")
def get_conversation_thread(
    peer_username: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    peer = db.scalar(select(User).where(User.username == peer_username.strip()))
    if not peer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Peer user not found")
    rows = list(
        db.scalars(
            select(DirectMessage)
            .where(
                or_(
                    (DirectMessage.sender_id == current_user.id) & (DirectMessage.recipient_id == peer.id),
                    (DirectMessage.sender_id == peer.id) & (DirectMessage.recipient_id == current_user.id),
                )
            )
            .order_by(DirectMessage.created_at.asc(), DirectMessage.id.asc())
        ).all()
    )
    return [
        {
            "id": m.id,
            "sender_id": m.sender_id,
            "recipient_id": m.recipient_id,
            "subject": m.subject,
            "body": m.body,
            "is_read": m.is_read,
            "created_at": m.created_at.isoformat(),
        }
        for m in rows
    ]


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


@router.delete("/reminders/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reminder(
    reminder_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rem = db.get(ScheduledReminder, reminder_id)
    if not rem or rem.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found")
    db.delete(rem)
    db.commit()


@router.get("/messages/unread-count")
def get_unread_messages_count(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cnt = int(
        db.scalar(
            select(func.count(DirectMessage.id)).where(
                DirectMessage.recipient_id == current_user.id,
                DirectMessage.is_read.is_(False),
            )
        )
        or 0
    )
    return {"unread_messages": cnt}


@router.post("/conversations/{peer_username}/read")
def mark_conversation_read(
    peer_username: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    peer = db.scalar(select(User).where(User.username == peer_username.strip()))
    if not peer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Peer user not found")
    res = db.execute(
        update(DirectMessage)
        .where(
            DirectMessage.sender_id == peer.id,
            DirectMessage.recipient_id == current_user.id,
            DirectMessage.is_read.is_(False),
        )
        .values(is_read=True)
    )
    db.commit()
    return {"status": "ok", "updated": int(res.rowcount or 0)}
