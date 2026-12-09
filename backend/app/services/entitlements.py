from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.billing import Subscription, SubscriptionStatus, SubscriptionTier

TIER_ENTITLEMENTS: dict[str, dict[str, Any]] = {
    SubscriptionTier.FREE.value: {
        "tier": "free",
        "monthly_ai_quota": 20,
        "can_host_paid_events": False,
        "can_access_premium_analytics": False,
        "max_private_orgs": 1,
        "priority_sandbox": False,
    },
    SubscriptionTier.PRO.value: {
        "tier": "pro",
        "monthly_ai_quota": 250,
        "can_host_paid_events": True,
        "can_access_premium_analytics": True,
        "max_private_orgs": 5,
        "priority_sandbox": True,
    },
    SubscriptionTier.ENTERPRISE.value: {
        "tier": "enterprise",
        "monthly_ai_quota": 2500,
        "can_host_paid_events": True,
        "can_access_premium_analytics": True,
        "max_private_orgs": 50,
        "priority_sandbox": True,
    },
}


def get_user_entitlements(db: Session, user_id: int) -> dict[str, Any]:
    sub = db.scalar(select(Subscription).where(Subscription.user_id == user_id))
    if not sub or sub.status != SubscriptionStatus.ACTIVE:
        return dict(TIER_ENTITLEMENTS[SubscriptionTier.FREE.value])
    return dict(TIER_ENTITLEMENTS.get(sub.tier.value, TIER_ENTITLEMENTS[SubscriptionTier.FREE.value]))


def require_entitlement(db: Session, user_id: int, feature_key: str) -> dict[str, Any]:
    ent = get_user_entitlements(db, user_id)
    if not ent.get(feature_key):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Upgrade to Pro or Enterprise to unlock '{feature_key}'",
        )
    return ent
