import csv
import hashlib
import hmac
import io
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.billing import Invoice, Subscription, SubscriptionStatus, SubscriptionTier
from app.models.promo import PromoCode
from app.models.user import User, UserRole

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
    promo_code: str | None = None


class PromoCodeCreate(BaseModel):
    code: str = Field(min_length=3, max_length=32)
    discount_percent: int = Field(default=20, ge=5, le=90)
    max_uses: int = Field(default=100, ge=1, le=10000)


class PromoValidateRequest(BaseModel):
    code: str = Field(min_length=1, max_length=32)
    tier: SubscriptionTier = SubscriptionTier.PRO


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
    sub.current_period_end = datetime.now(UTC) + timedelta(days=30)
    db.add(sub)

    price_cents = int(plan["price_monthly_cents"])
    if payload.promo_code and price_cents > 0:
        promo = db.scalar(
            select(PromoCode).where(PromoCode.code == payload.promo_code.strip().upper(), PromoCode.is_active.is_(True))
        )
        if not promo or promo.used_count >= promo.max_uses:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired promo code")
        price_cents = int(round(price_cents * (1.0 - promo.discount_percent / 100.0)))
        promo.used_count += 1
        db.add(promo)

    if price_cents > 0:
        db.add(
            Invoice(
                user_id=current_user.id,
                amount_cents=price_cents,
                tier=payload.tier,
                status="paid",
            )
        )

    db.commit()
    db.refresh(sub)
    return sub


@router.post("/promo-codes", status_code=status.HTTP_201_CREATED)
def create_promo_code(
    payload: PromoCodeCreate,
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    norm = payload.code.strip().upper()
    if db.scalar(select(PromoCode).where(PromoCode.code == norm)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Promo code already exists")
    promo = PromoCode(code=norm, discount_percent=payload.discount_percent, max_uses=payload.max_uses)
    db.add(promo)
    db.commit()
    db.refresh(promo)
    return {"id": promo.id, "code": promo.code, "discount_percent": promo.discount_percent}


@router.get("/promo-codes")
def list_promo_codes(
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    rows = list(db.scalars(select(PromoCode).order_by(PromoCode.id.desc())).all())
    return [
        {
            "id": p.id,
            "code": p.code,
            "discount_percent": p.discount_percent,
            "max_uses": p.max_uses,
            "used_count": p.used_count,
            "is_active": p.is_active,
        }
        for p in rows
    ]


@router.post("/promo-codes/validate")
def validate_promo_code(
    payload: PromoValidateRequest,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    norm = payload.code.strip().upper()
    promo = db.scalar(
        select(PromoCode).where(PromoCode.code == norm, PromoCode.is_active.is_(True))
    )
    if not promo or promo.used_count >= promo.max_uses:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired promo code")
    original_cents = int(PLANS[payload.tier]["price_monthly_cents"])
    discounted_cents = int(round(original_cents * (1.0 - promo.discount_percent / 100.0)))
    return {
        "valid": True,
        "code": promo.code,
        "discount_percent": promo.discount_percent,
        "original_cents": original_cents,
        "discounted_cents": discounted_cents,
    }


@router.post("/promo-codes/{promo_id}/deactivate")
def deactivate_promo_code(
    promo_id: int,
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    promo = db.get(PromoCode, promo_id)
    if not promo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Promo code not found")
    promo.is_active = False
    db.add(promo)
    db.commit()
    return {"id": promo.id, "code": promo.code, "is_active": promo.is_active}


@router.post("/webhook/stripe")
async def stripe_webhook(
    request: Request,
    x_stripe_signature: str | None = Header(default=None),
):
    settings = get_settings()
    body = await request.body()
    if settings.STRIPE_WEBHOOK_SECRET:
        expected = hmac.new(settings.STRIPE_WEBHOOK_SECRET.encode("utf-8"), body, hashlib.sha256).hexdigest()
        if not x_stripe_signature or not hmac.compare_digest(expected, x_stripe_signature):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook signature")
    return {"received": True, "bytes": len(body)}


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
def list_invoices(
    tier: SubscriptionTier | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Invoice).where(Invoice.user_id == current_user.id)
    if tier is not None:
        stmt = stmt.where(Invoice.tier == tier)
    return list(db.scalars(stmt.order_by(Invoice.created_at.desc()).limit(limit)).all())


@router.get("/summary")
def get_billing_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sub = db.scalar(select(Subscription).where(Subscription.user_id == current_user.id))
    total_invoices = int(
        db.scalar(select(func.count(Invoice.id)).where(Invoice.user_id == current_user.id)) or 0
    )
    total_spent_cents = int(
        db.scalar(select(func.coalesce(func.sum(Invoice.amount_cents), 0)).where(Invoice.user_id == current_user.id))
        or 0
    )
    return {
        "tier": sub.tier.value if sub else SubscriptionTier.FREE.value,
        "status": sub.status.value if sub else SubscriptionStatus.ACTIVE.value,
        "monthly_ai_quota": sub.monthly_ai_quota if sub else PLANS[SubscriptionTier.FREE]["monthly_ai_quota"],
        "current_period_end": sub.current_period_end.isoformat() if sub and sub.current_period_end else None,
        "total_invoices": total_invoices,
        "total_spent_cents": total_spent_cents,
    }


@router.get("/invoices/export")
def export_invoices_csv(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = list(
        db.scalars(select(Invoice).where(Invoice.user_id == current_user.id).order_by(Invoice.created_at.desc())).all()
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["invoice_id", "tier", "amount_cents", "currency", "status", "created_at"])
    for inv in rows:
        writer.writerow(
            [inv.id, inv.tier.value, inv.amount_cents, inv.currency, inv.status, inv.created_at.isoformat()]
        )
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="questarena_invoices.csv"'},
    )
