import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.billing import Invoice, Subscription, SubscriptionStatus, SubscriptionTier
from app.models.user import User

router = APIRouter(prefix="/billing", tags=["Business & Billing"])

PLANS = {
    SubscriptionTier.FREE: {
        "tier": "free",
        "name": "Starter",
        "price_monthly_cents": 0,
        "monthly_ai_quota": 20,
        "features": ["Public challenges", "Global leaderboard", "20 AI coaching requests/mo"],
    },
    SubscriptionTier.PRO: {
        "tier": "pro",
        "name": "Pro Competitor",
        "price_monthly_cents": 1900,
        "monthly_ai_quota": 250,
        "features": ["All 4 challenge arenas", "Unlimited tournaments", "250 AI coaching requests/mo", "Priority sandbox"],
    },
    SubscriptionTier.ENTERPRISE: {
        "tier": "enterprise",
        "name": "Enterprise Org",
        "price_monthly_cents": 9900,
        "monthly_ai_quota": 2500,
        "features": ["Private org portals", "Custom analytics", "2,500 AI requests/mo", "Dedicated SLA"],
    },
}


class CheckoutRequest(BaseModel):
    tier: SubscriptionTier


class SubscriptionOut(BaseModel):
    id: int
    user_id: int
    tier: SubscriptionTier
    status: SubscriptionStatus
    provider: str
    monthly_ai_quota: int
    current_period_end: datetime | None

    model_config = {"from_attributes": True}


class InvoiceOut(BaseModel):
    id: int
    amount_cents: int
    currency: str
    tier: SubscriptionTier
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("/plans")
def list_plans():
    return list(PLANS.values())


@router.get("/subscription", response_model=SubscriptionOut)
def get_my_subscription(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = db.scalar(select(Subscription).where(Subscription.user_id == current_user.id))
    if not sub:
        sub = Subscription(
            user_id=current_user.id,
            tier=SubscriptionTier.FREE,
            status=SubscriptionStatus.ACTIVE,
            provider=get_settings().BILLING_PROVIDER,
            monthly_ai_quota=PLANS[SubscriptionTier.FREE]["monthly_ai_quota"],
        )
        db.add(sub)
        db.commit()
        db.refresh(sub)
    return sub


@router.post("/checkout", response_model=SubscriptionOut)
def checkout_plan(
    payload: CheckoutRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plan = PLANS.get(payload.tier)
    if not plan:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported plan tier")

    settings = get_settings()
    sub = db.scalar(select(Subscription).where(Subscription.user_id == current_user.id))
    if not sub:
        sub = Subscription(user_id=current_user.id)

    sub.tier = payload.tier
    sub.status = SubscriptionStatus.ACTIVE
    sub.provider = settings.BILLING_PROVIDER
    sub.external_subscription_id = f"sub_{uuid.uuid4().hex[:12]}"
    sub.monthly_ai_quota = int(plan["monthly_ai_quota"])
    sub.current_period_end = datetime.now(timezone.utc) + timedelta(days=30)
    db.add(sub)

    if int(plan["price_monthly_cents"]) > 0:
        db.add(
            Invoice(
                user_id=current_user.id,
                amount_cents=int(plan["price_monthly_cents"]),
                tier=payload.tier,
                status="paid",
            )
        )

    db.commit()
    db.refresh(sub)
    return sub


@router.post("/cancel", response_model=SubscriptionOut)
def cancel_subscription(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = db.scalar(select(Subscription).where(Subscription.user_id == current_user.id))
    if not sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active subscription")
    sub.tier = SubscriptionTier.FREE
    sub.status = SubscriptionStatus.CANCELED
    sub.monthly_ai_quota = PLANS[SubscriptionTier.FREE]["monthly_ai_quota"]
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub


@router.get("/invoices", response_model=list[InvoiceOut])
def list_invoices(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(Invoice).where(Invoice.user_id == current_user.id).order_by(Invoice.created_at.desc())
    return list(db.scalars(stmt).all())
