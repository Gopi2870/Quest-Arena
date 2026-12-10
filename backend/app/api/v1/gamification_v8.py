import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.gamification import XPTransaction
from app.models.notification import NotificationCategory
from app.models.rewards_v2 import RewardCatalogItem, RewardRedemption, RewardRule
from app.models.user import User, UserRole
from app.services.notification_service import create_notification

router = APIRouter(prefix="/gamification", tags=["Gamification"])

DEFAULT_CATALOG = [
    {
        "code": "title-code-ronin",
        "title": "Profile Title: Code Ronin",
        "description": "Display the Code Ronin badge title on leaderboards and arena rooms.",
        "xp_cost": 100,
        "category": "title",
        "stock_remaining": None,
    },
    {
        "code": "boost-2x-arena",
        "title": "2x Arena XP Boost",
        "description": "Highlight your next competitive sprint with a 2x XP boost token.",
        "xp_cost": 250,
        "category": "boost",
        "stock_remaining": 100,
    },
    {
        "code": "mentor-priority-pass",
        "title": "Mentor Priority Pass",
        "description": "Fast-track pairing with top-rated peer mentors.",
        "xp_cost": 400,
        "category": "perk",
        "stock_remaining": 50,
    },
    {
        "code": "golden-avatar-frame",
        "title": "Golden Frame Avatar",
        "description": "Unlock a gilded frame around your Hall of Fame profile card.",
        "xp_cost": 600,
        "category": "badge",
        "stock_remaining": None,
    },
]

DEFAULT_RULES = [
    {"rule_key": "daily_checkin", "description": "Base daily check-in XP", "xp_amount": 25, "max_per_day": 1},
    {"rule_key": "referral_bonus", "description": "Mutual referral XP bonus", "xp_amount": 100, "max_per_day": 10},
    {"rule_key": "coding_pass", "description": "Passed coding challenge bonus", "xp_amount": 100, "max_per_day": 20},
]


class RedeemRequest(BaseModel):
    idempotency_key: str | None = Field(default=None, max_length=128)


class RuleUpdateRequest(BaseModel):
    xp_amount: int = Field(ge=0, le=5000)
    max_per_day: int = Field(ge=1, le=500)
    is_active: bool = True


def _ensure_defaults(db: Session) -> None:
    if not db.scalar(select(RewardCatalogItem.id).limit(1)):
        for item in DEFAULT_CATALOG:
            db.add(RewardCatalogItem(**item))
    if not db.scalar(select(RewardRule.id).limit(1)):
        for rule in DEFAULT_RULES:
            db.add(RewardRule(**rule))
    db.commit()


@router.get("/rewards/catalog")
def list_reward_catalog(db: Session = Depends(get_db)):
    _ensure_defaults(db)
    items = db.scalars(
        select(RewardCatalogItem).where(RewardCatalogItem.is_active.is_(True)).order_by(RewardCatalogItem.xp_cost.asc())
    ).all()
    return [
        {
            "id": i.id,
            "code": i.code,
            "title": i.title,
            "description": i.description,
            "xp_cost": i.xp_cost,
            "category": i.category,
            "stock_remaining": i.stock_remaining,
        }
        for i in items
    ]


@router.post("/rewards/{item_id}/redeem", status_code=status.HTTP_201_CREATED)
def redeem_catalog_reward(
    item_id: int,
    payload: RedeemRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _ensure_defaults(db)
    idem_key = (payload.idempotency_key if payload and payload.idempotency_key else f"redeem:{current_user.id}:{item_id}:{uuid.uuid4().hex[:10]}")

    existing = db.scalar(
        select(RewardRedemption).where(
            RewardRedemption.idempotency_key == idem_key,
            RewardRedemption.user_id == current_user.id,
        )
    )
    if existing:
        return {
            "id": existing.id,
            "reward_item_id": existing.reward_item_id,
            "xp_spent": existing.xp_spent,
            "status": existing.status,
            "idempotent_replay": True,
            "remaining_xp": current_user.xp,
        }

    item = db.get(RewardCatalogItem, item_id)
    if not item or not item.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reward item not found")
    if item.stock_remaining is not None and item.stock_remaining <= 0:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Reward item is out of stock")
    if current_user.xp < item.xp_cost:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient XP: need {item.xp_cost}, have {current_user.xp}",
        )

    current_user.xp -= item.xp_cost
    if item.stock_remaining is not None:
        item.stock_remaining -= 1

    redemption = RewardRedemption(
        user_id=current_user.id,
        reward_item_id=item.id,
        xp_spent=item.xp_cost,
        idempotency_key=idem_key,
        status="fulfilled",
    )
    ledger = XPTransaction(
        user_id=current_user.id,
        amount=-item.xp_cost,
        reason=f"Redeemed reward: {item.title}",
        reference_key=f"reward-spend:{idem_key}",
    )
    db.add_all([current_user, item, redemption, ledger])
    create_notification(
        db,
        user_id=current_user.id,
        category=NotificationCategory.XP_EARNED,
        title="Reward Redeemed",
        message=f"You redeemed '{item.title}' for {item.xp_cost} XP.",
    )
    db.commit()
    db.refresh(redemption)
    return {
        "id": redemption.id,
        "reward_item_id": item.id,
        "title": item.title,
        "xp_spent": item.xp_cost,
        "status": redemption.status,
        "idempotent_replay": False,
        "remaining_xp": current_user.xp,
    }


@router.get("/rewards/eligibility")
def reward_eligibility_for_user(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Server-authoritative reward eligibility and XP shortfall breakdown."""
    _ensure_defaults(db)
    items = db.scalars(
        select(RewardCatalogItem).where(RewardCatalogItem.is_active.is_(True)).order_by(RewardCatalogItem.xp_cost.asc())
    ).all()
    redeemed = db.scalars(
        select(RewardRedemption).where(RewardRedemption.user_id == current_user.id)
    ).all()
    counts: dict[int, int] = {}
    for r in redeemed:
        counts[r.reward_item_id] = counts.get(r.reward_item_id, 0) + 1

    return {
        "current_xp": current_user.xp,
        "items": [
            {
                "id": item.id,
                "code": item.code,
                "title": item.title,
                "xp_cost": item.xp_cost,
                "in_stock": item.stock_remaining is None or item.stock_remaining > 0,
                "xp_shortfall": max(0, item.xp_cost - current_user.xp),
                "eligible": (
                    current_user.xp >= item.xp_cost
                    and (item.stock_remaining is None or item.stock_remaining > 0)
                ),
                "redeemed_count": counts.get(item.id, 0),
            }
            for item in items
        ],
    }


@router.get("/ledger/verify")
def verify_my_xp_ledger(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Verify user's XP balance against immutable XPTransaction ledger entries."""
    txs = db.scalars(
        select(XPTransaction).where(XPTransaction.user_id == current_user.id)
    ).all()
    minted = sum(t.amount for t in txs if t.amount > 0)
    spent = abs(sum(t.amount for t in txs if t.amount < 0))
    net_ledger = minted - spent
    return {
        "user_id": current_user.id,
        "profile_xp": current_user.xp,
        "ledger_net_xp": net_ledger,
        "total_minted": minted,
        "total_spent": spent,
        "transaction_count": len(txs),
        "balanced": current_user.xp == net_ledger,
    }


@router.get("/rewards/history")
def list_my_reward_redemptions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(RewardRedemption, RewardCatalogItem.title, RewardCatalogItem.category)
        .join(RewardCatalogItem, RewardCatalogItem.id == RewardRedemption.reward_item_id)
        .where(RewardRedemption.user_id == current_user.id)
        .order_by(desc(RewardRedemption.created_at))
    ).all()
    return [
        {
            "id": r.id,
            "reward_item_id": r.reward_item_id,
            "title": title,
            "category": cat,
            "xp_spent": r.xp_spent,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r, title, cat in rows
    ]


@router.get("/rules")
def list_reward_rules(db: Session = Depends(get_db)):
    _ensure_defaults(db)
    rules = db.scalars(select(RewardRule).order_by(RewardRule.rule_key.asc())).all()
    return [
        {
            "rule_key": r.rule_key,
            "description": r.description,
            "xp_amount": r.xp_amount,
            "max_per_day": r.max_per_day,
            "is_active": r.is_active,
        }
        for r in rules
    ]


@router.patch("/rules/{rule_key}")
def update_reward_rule(
    rule_key: str,
    payload: RuleUpdateRequest,
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    _ensure_defaults(db)
    rule = db.scalar(select(RewardRule).where(RewardRule.rule_key == rule_key))
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reward rule not found")
    rule.xp_amount = payload.xp_amount
    rule.max_per_day = payload.max_per_day
    rule.is_active = payload.is_active
    rule.updated_at = datetime.now(UTC)
    db.add(rule)
    db.commit()
    return {
        "rule_key": rule.rule_key,
        "xp_amount": rule.xp_amount,
        "max_per_day": rule.max_per_day,
        "is_active": rule.is_active,
    }


@router.get("/ledger/history")
def get_xp_ledger_history(
    direction: str | None = Query(default=None, pattern="^(credit|debit)$"),
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(XPTransaction).where(XPTransaction.user_id == current_user.id)
    count_stmt = select(func.count(XPTransaction.id)).where(XPTransaction.user_id == current_user.id)
    if direction == "credit":
        stmt = stmt.where(XPTransaction.amount > 0)
        count_stmt = count_stmt.where(XPTransaction.amount > 0)
    elif direction == "debit":
        stmt = stmt.where(XPTransaction.amount < 0)
        count_stmt = count_stmt.where(XPTransaction.amount < 0)

    total = int(db.scalar(count_stmt) or 0)
    rows = list(db.scalars(stmt.order_by(desc(XPTransaction.created_at), desc(XPTransaction.id)).offset(offset).limit(limit)).all())
    return {
        "total": total,
        "items": [
            {
                "id": t.id,
                "amount": t.amount,
                "reason": t.reason,
                "reference_key": t.reference_key,
                "created_at": t.created_at.isoformat(),
            }
            for t in rows
        ],
    }


@router.get("/rewards/popular")
def list_popular_rewards(db: Session = Depends(get_db)):
    _ensure_defaults(db)
    rows = db.execute(
        select(
            RewardCatalogItem,
            func.count(RewardRedemption.id).label("redeemed_count"),
        )
        .outerjoin(RewardRedemption, RewardRedemption.reward_item_id == RewardCatalogItem.id)
        .where(RewardCatalogItem.is_active.is_(True))
        .group_by(RewardCatalogItem.id)
        .order_by(desc("redeemed_count"), RewardCatalogItem.xp_cost.asc())
    ).all()
    return [
        {
            "id": item.id,
            "code": item.code,
            "title": item.title,
            "category": item.category,
            "xp_cost": item.xp_cost,
            "redeemed_count": int(cnt),
        }
        for item, cnt in rows
    ]
