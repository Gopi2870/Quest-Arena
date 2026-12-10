import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.billing import Invoice, SubscriptionTier
from app.models.billing_v14 import PaidEvent, PaidEventTicket
from app.models.challenge import Submission
from app.models.user import User, UserRole
from app.services.entitlements import get_user_entitlements, require_entitlement

router = APIRouter(prefix="/billing", tags=["Business & Billing"])


class PaidEventCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    ticket_price_cents: int = Field(ge=100, le=1000000)
    capacity: int = Field(default=100, ge=2, le=10000)
    tournament_id: int | None = None


class TicketPurchaseRequest(BaseModel):
    idempotency_key: str | None = Field(default=None, max_length=128)


@router.get("/entitlements/my")
def get_my_entitlements(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_user_entitlements(db, current_user.id)


@router.get("/premium-analytics")
def get_premium_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    entitlements = require_entitlement(db, current_user.id, "can_access_premium_analytics")
    total_users = db.scalar(select(func.count(User.id))) or 0
    total_subs = db.scalar(select(func.count(Submission.id))) or 0
    passed_subs = db.scalar(select(func.count(Submission.id)).where(Submission.passed.is_(True))) or 0
    pass_rate = round((passed_subs / total_subs) * 100.0, 2) if total_subs else 0.0
    return {
        "tier": entitlements["tier"],
        "total_platform_users": int(total_users),
        "total_submissions": int(total_subs),
        "global_pass_rate_percent": pass_rate,
    }


@router.get("/paid-events")
def list_paid_events(db: Session = Depends(get_db)):
    events = db.scalars(
        select(PaidEvent).where(PaidEvent.is_active.is_(True)).order_by(desc(PaidEvent.created_at))
    ).all()
    return [
        {
            "id": e.id,
            "host_user_id": e.host_user_id,
            "title": e.title,
            "ticket_price_cents": e.ticket_price_cents,
            "currency": e.currency,
            "capacity": e.capacity,
            "tickets_sold": e.tickets_sold,
        }
        for e in events
    ]


@router.post("/paid-events", status_code=status.HTTP_201_CREATED)
def create_paid_event(
    payload: PaidEventCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_entitlement(db, current_user.id, "can_host_paid_events")
    ev = PaidEvent(
        host_user_id=current_user.id,
        tournament_id=payload.tournament_id,
        title=payload.title.strip(),
        ticket_price_cents=payload.ticket_price_cents,
        capacity=payload.capacity,
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return {
        "id": ev.id,
        "title": ev.title,
        "ticket_price_cents": ev.ticket_price_cents,
        "capacity": ev.capacity,
        "tickets_sold": ev.tickets_sold,
    }


@router.post("/paid-events/{event_id}/purchase", status_code=status.HTTP_201_CREATED)
def purchase_event_ticket(
    event_id: int,
    payload: TicketPurchaseRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    idem_key = (
        payload.idempotency_key
        if payload and payload.idempotency_key
        else f"ticket:{event_id}:{current_user.id}:{uuid.uuid4().hex[:10]}"
    )
    existing = db.scalar(select(PaidEventTicket).where(PaidEventTicket.idempotency_key == idem_key))
    if existing:
        return {
            "ticket_id": existing.id,
            "event_id": existing.event_id,
            "amount_paid_cents": existing.amount_paid_cents,
            "status": existing.status,
            "idempotent_replay": True,
        }

    ev = db.get(PaidEvent, event_id)
    if not ev or not ev.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paid event not found")
    if ev.tickets_sold >= ev.capacity:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Event is sold out")

    ev.tickets_sold += 1
    ticket = PaidEventTicket(
        event_id=ev.id,
        user_id=current_user.id,
        amount_paid_cents=ev.ticket_price_cents,
        idempotency_key=idem_key,
        status="confirmed",
    )
    invoice = Invoice(
        user_id=current_user.id,
        amount_cents=ev.ticket_price_cents,
        currency=ev.currency,
        tier=SubscriptionTier.PRO,
        status="paid",
    )
    db.add_all([ev, ticket, invoice])
    db.commit()
    db.refresh(ticket)
    return {
        "ticket_id": ticket.id,
        "event_id": ev.id,
        "amount_paid_cents": ticket.amount_paid_cents,
        "status": ticket.status,
        "idempotent_replay": False,
    }


@router.get("/paid-events/my-tickets")
def list_my_event_tickets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(PaidEventTicket, PaidEvent.title)
        .join(PaidEvent, PaidEvent.id == PaidEventTicket.event_id)
        .where(PaidEventTicket.user_id == current_user.id)
        .order_by(PaidEventTicket.id.desc())
    ).all()
    return [
        {
            "ticket_id": t.id,
            "event_id": t.event_id,
            "event_title": title,
            "amount_paid_cents": t.amount_paid_cents,
            "status": t.status,
        }
        for t, title in rows
    ]


@router.get("/paid-events/{event_id}/tickets")
def list_event_tickets_roster(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ev = db.get(PaidEvent, event_id)
    if not ev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paid event not found")
    if ev.host_user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only event organizer can view roster")
    rows = db.execute(
        select(PaidEventTicket, User.username)
        .join(User, User.id == PaidEventTicket.user_id)
        .where(PaidEventTicket.event_id == event_id)
        .order_by(PaidEventTicket.id.asc())
    ).all()
    return [
        {
            "ticket_id": t.id,
            "user_id": t.user_id,
            "username": uname,
            "amount_paid_cents": t.amount_paid_cents,
            "status": t.status,
        }
        for t, uname in rows
    ]


@router.post("/paid-events/{event_id}/tickets/{ticket_id}/check-in")
def check_in_event_ticket(
    event_id: int,
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ev = db.get(PaidEvent, event_id)
    if not ev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paid event not found")
    if ev.host_user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only event organizer can check in tickets")
    ticket = db.scalar(
        select(PaidEventTicket).where(PaidEventTicket.id == ticket_id, PaidEventTicket.event_id == event_id)
    )
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found for this event")
    already = ticket.status == "checked_in"
    if not already:
        ticket.status = "checked_in"
        db.add(ticket)
        db.commit()
    return {"ticket_id": ticket.id, "status": ticket.status, "already_checked_in": already}
