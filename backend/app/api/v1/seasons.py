import re
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.season import Season, SeasonStanding, compute_rank_tier
from app.models.user import User, UserRole
from app.services.gamification_service import award_xp

router = APIRouter(prefix="/seasons", tags=["Competitive Seasons"])


class SeasonCreate(BaseModel):
    name: str = Field(min_length=3, max_length=120)
    xp_multiplier: float = Field(default=1.5, ge=1.0, le=5.0)


class SeasonOut(BaseModel):
    id: int
    name: str
    slug: str
    xp_multiplier: float
    is_active: bool
    starts_at: datetime

    model_config = {"from_attributes": True}


class SeasonXPRecord(BaseModel):
    xp_earned: int = Field(ge=1, le=5000)
    won: bool = True


@router.get("", response_model=list[SeasonOut])
def list_seasons(db: Session = Depends(get_db)):
    return list(db.scalars(select(Season).order_by(Season.starts_at.desc())).all())


@router.get("/active", response_model=list[SeasonOut])
def list_active_seasons(db: Session = Depends(get_db)):
    return list(db.scalars(select(Season).where(Season.is_active.is_(True)).order_by(Season.starts_at.desc())).all())


@router.get("/my-history")
def get_my_season_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(SeasonStanding, Season)
        .join(Season, Season.id == SeasonStanding.season_id)
        .where(SeasonStanding.user_id == current_user.id)
        .order_by(Season.starts_at.desc())
    ).all()
    return [
        {
            "season_id": season.id,
            "season_name": season.name,
            "is_active": season.is_active,
            "season_xp": st.season_xp,
            "wins": st.wins,
            "rank_tier": st.rank_tier,
            "starts_at": season.starts_at.isoformat(),
        }
        for st, season in rows
    ]


@router.post("", response_model=SeasonOut, status_code=status.HTTP_201_CREATED)
def create_season(
    payload: SeasonCreate,
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    slug = re.sub(r"[^a-z0-9]+", "-", payload.name.lower()).strip("-")
    if db.scalar(select(Season).where(Season.slug == slug)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Season already exists")
    season = Season(name=payload.name, slug=slug, xp_multiplier=payload.xp_multiplier)
    db.add(season)
    db.commit()
    db.refresh(season)
    return season


@router.post("/{season_id}/record-xp")
def record_season_xp(
    season_id: int,
    payload: SeasonXPRecord,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    season = db.get(Season, season_id)
    if not season or not season.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active season not found")
    standing = db.scalar(
        select(SeasonStanding).where(
            SeasonStanding.season_id == season_id,
            SeasonStanding.user_id == current_user.id,
        )
    )
    if not standing:
        standing = SeasonStanding(season_id=season_id, user_id=current_user.id, season_xp=0, wins=0)

    gained = int(round(payload.xp_earned * season.xp_multiplier))
    standing.season_xp += gained
    if payload.won:
        standing.wins += 1
    standing.rank_tier = compute_rank_tier(standing.season_xp)
    db.add(standing)
    db.commit()
    db.refresh(standing)
    return {
        "season_id": season_id,
        "user_id": current_user.id,
        "season_xp": standing.season_xp,
        "wins": standing.wins,
        "rank_tier": standing.rank_tier,
    }


@router.get("/{season_id}/leaderboard")
def get_season_leaderboard(season_id: int, db: Session = Depends(get_db)):
    if not db.get(Season, season_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Season not found")
    rows = db.execute(
        select(SeasonStanding, User.username)
        .join(User, User.id == SeasonStanding.user_id)
        .where(SeasonStanding.season_id == season_id)
        .order_by(SeasonStanding.season_xp.desc())
        .limit(50)
    ).all()
    return [
        {
            "rank": idx,
            "user_id": st.user_id,
            "username": uname,
            "season_xp": st.season_xp,
            "wins": st.wins,
            "rank_tier": st.rank_tier,
        }
        for idx, (st, uname) in enumerate(rows, start=1)
    ]


@router.get("/{season_id}/standings/my")
def get_my_season_standing(
    season_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not db.get(Season, season_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Season not found")
    standing = db.scalar(
        select(SeasonStanding).where(
            SeasonStanding.season_id == season_id,
            SeasonStanding.user_id == current_user.id,
        )
    )
    if not standing:
        return {
            "season_id": season_id,
            "user_id": current_user.id,
            "season_xp": 0,
            "wins": 0,
            "rank_tier": "Bronze",
            "rank": None,
        }
    higher = list(
        db.scalars(
            select(SeasonStanding.id).where(
                SeasonStanding.season_id == season_id,
                SeasonStanding.season_xp > standing.season_xp,
            )
        ).all()
    )
    return {
        "season_id": season_id,
        "user_id": current_user.id,
        "season_xp": standing.season_xp,
        "wins": standing.wins,
        "rank_tier": standing.rank_tier,
        "rank": len(higher) + 1,
    }


@router.post("/{season_id}/close", response_model=SeasonOut)
def close_season(
    season_id: int,
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    season = db.get(Season, season_id)
    if not season:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Season not found")
    season.is_active = False
    db.add(season)
    db.commit()
    db.refresh(season)
    return season


TIER_REWARD_XP = {
    "Grandmaster": 500,
    "Diamond": 350,
    "Platinum": 250,
    "Gold": 150,
    "Silver": 100,
    "Bronze": 50,
}


@router.post("/{season_id}/claim-reward")
def claim_season_reward(
    season_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    season = db.get(Season, season_id)
    if not season:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Season not found")
    if season.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Season rewards can only be claimed after season ends",
        )
    standing = db.scalar(
        select(SeasonStanding).where(
            SeasonStanding.season_id == season_id,
            SeasonStanding.user_id == current_user.id,
        )
    )
    if not standing or standing.season_xp <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No season participation XP recorded",
        )
    reward_xp = TIER_REWARD_XP.get(standing.rank_tier, 50)
    tx = award_xp(
        db,
        user_id=current_user.id,
        amount=reward_xp,
        reason=f"Season reward ({standing.rank_tier}): {season.name}",
        reference_key=f"season:{season_id}:reward:{current_user.id}",
    )
    db.commit()
    db.refresh(current_user)
    return {
        "season_id": season_id,
        "rank_tier": standing.rank_tier,
        "reward_xp": reward_xp,
        "awarded": tx is not None,
        "total_xp": current_user.xp,
    }
