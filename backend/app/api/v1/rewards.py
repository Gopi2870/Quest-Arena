import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.rewards import DailyCheckIn, ReferralInvite
from app.models.user import User
from app.services.gamification_service import award_xp

router = APIRouter(prefix="/rewards", tags=["Rewards & Referrals"])


class RedeemReferralRequest(BaseModel):
    referral_code: str


@router.post("/daily-checkin")
def daily_checkin(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    existing = db.scalar(
        select(DailyCheckIn).where(DailyCheckIn.user_id == current_user.id, DailyCheckIn.checkin_date == today)
    )
    if existing:
        return {"already_checked_in": True, "checkin_date": today, "xp_awarded": existing.xp_awarded}

    bonus = min(100, 25 + current_user.streak_days * 5)
    checkin = DailyCheckIn(user_id=current_user.id, checkin_date=today, xp_awarded=bonus)
    db.add(checkin)
    award_xp(
        db,
        user_id=current_user.id,
        amount=bonus,
        reason=f"Daily check-in ({today})",
        reference_key=f"checkin:{current_user.id}:{today}",
    )
    db.commit()
    return {"already_checked_in": False, "checkin_date": today, "xp_awarded": bonus}


@router.get("/referral-code")
def get_or_create_referral_code(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    invite = db.scalar(
        select(ReferralInvite).where(
            ReferralInvite.referrer_id == current_user.id,
            ReferralInvite.redeemed_by_user_id.is_(None),
        )
    )
    if not invite:
        invite = ReferralInvite(
            referrer_id=current_user.id,
            referral_code=f"REF-{uuid.uuid4().hex[:8].upper()}",
        )
        db.add(invite)
        db.commit()
        db.refresh(invite)
    return {"referral_code": invite.referral_code, "bonus_xp": invite.bonus_xp}


@router.post("/redeem-referral")
def redeem_referral(
    payload: RedeemReferralRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    invite = db.scalar(
        select(ReferralInvite).where(ReferralInvite.referral_code == payload.referral_code.strip().upper())
    )
    if not invite:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid referral code")
    if invite.referrer_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot redeem your own referral code")
    if invite.redeemed_by_user_id is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Referral code already redeemed")
    already_referred = db.scalar(
        select(ReferralInvite).where(ReferralInvite.redeemed_by_user_id == current_user.id)
    )
    if already_referred:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="You have already redeemed a referral code")

    invite.redeemed_by_user_id = current_user.id
    db.add(invite)
    award_xp(
        db,
        user_id=invite.referrer_id,
        amount=invite.bonus_xp,
        reason="Referral bonus (referrer)",
        reference_key=f"referral:{invite.id}:referrer:{invite.referrer_id}",
    )
    award_xp(
        db,
        user_id=current_user.id,
        amount=invite.bonus_xp,
        reason="Referral welcome bonus",
        reference_key=f"referral:{invite.id}:referee:{current_user.id}",
    )
    db.commit()
    return {"status": "redeemed", "bonus_xp": invite.bonus_xp}


@router.get("/summary")
def rewards_summary(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    checked_in_today = (
        db.scalar(
            select(DailyCheckIn).where(
                DailyCheckIn.user_id == current_user.id,
                DailyCheckIn.checkin_date == today,
            )
        )
        is not None
    )
    total_checkins = (
        db.scalar(
            select(func.count(DailyCheckIn.id)).where(DailyCheckIn.user_id == current_user.id)
        )
        or 0
    )
    redeemed_referrals = (
        db.scalar(
            select(func.count(ReferralInvite.id)).where(
                ReferralInvite.referrer_id == current_user.id,
                ReferralInvite.redeemed_by_user_id.is_not(None),
            )
        )
        or 0
    )
    active_invite = db.scalar(
        select(ReferralInvite).where(
            ReferralInvite.referrer_id == current_user.id,
            ReferralInvite.redeemed_by_user_id.is_(None),
        )
    )
    return {
        "checked_in_today": checked_in_today,
        "checkin_date": today,
        "streak_days": current_user.streak_days,
        "total_checkins": total_checkins,
        "redeemed_referrals": redeemed_referrals,
        "active_referral_code": active_invite.referral_code if active_invite else None,
        "next_checkin_xp": min(100, 25 + current_user.streak_days * 5),
    }


@router.get("/checkins/history")
def get_checkin_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = list(
        db.scalars(
            select(DailyCheckIn)
            .where(DailyCheckIn.user_id == current_user.id)
            .order_by(DailyCheckIn.checkin_date.desc())
            .limit(30)
        ).all()
    )
    return [{"checkin_date": r.checkin_date, "xp_awarded": r.xp_awarded} for r in rows]


@router.get("/referrals/leaderboard")
def get_referral_leaderboard(db: Session = Depends(get_db)):
    rows = db.execute(
        select(
            User.username,
            func.count(ReferralInvite.id).label("redeemed_count"),
            func.coalesce(func.sum(ReferralInvite.bonus_xp), 0).label("total_referral_xp"),
        )
        .join(User, User.id == ReferralInvite.referrer_id)
        .where(ReferralInvite.redeemed_by_user_id.is_not(None))
        .group_by(User.id, User.username)
        .order_by(func.count(ReferralInvite.id).desc())
        .limit(20)
    ).all()
    return [
        {
            "rank": idx,
            "username": r.username,
            "redeemed_count": int(r.redeemed_count),
            "total_referral_xp": int(r.total_referral_xp),
        }
        for idx, r in enumerate(rows, start=1)
    ]


@router.get("/referrals/validate/{referral_code}")
def validate_referral_code(referral_code: str, db: Session = Depends(get_db)):
    invite = db.scalar(
        select(ReferralInvite).where(ReferralInvite.referral_code == referral_code.strip().upper())
    )
    if not invite:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid referral code")
    already_redeemed = invite.redeemed_by_user_id is not None
    return {
        "referral_code": invite.referral_code,
        "valid": not already_redeemed,
        "already_redeemed": already_redeemed,
        "bonus_xp": invite.bonus_xp,
    }


@router.get("/referrals/my")
def list_my_referrals(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = list(
        db.scalars(
            select(ReferralInvite)
            .where(ReferralInvite.referrer_id == current_user.id)
            .order_by(ReferralInvite.id.desc())
        ).all()
    )
    return [
        {
            "id": r.id,
            "referral_code": r.referral_code,
            "bonus_xp": r.bonus_xp,
            "redeemed": r.redeemed_by_user_id is not None,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
