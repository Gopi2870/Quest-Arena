from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, get_optional_user
from app.models.audit import AuditLog
from app.models.certificate import Certificate
from app.models.challenge import Challenge, Submission
from app.models.gamification import Badge, UserBadge
from app.models.portfolio_v13 import PortfolioProfile
from app.models.tournament import TeamMember, Tournament
from app.models.user import User

router = APIRouter(prefix="/portfolio", tags=["Portfolio & Certificates"])


class PortfolioSettingsUpdate(BaseModel):
    is_public: bool = True
    headline: str = Field(default="", max_length=200)
    github_username: str = Field(default="", max_length=80)
    website_url: str = Field(default="", max_length=255)
    skills: list[str] = Field(default_factory=list, max_length=30)


def _get_or_create_profile(db: Session, user_id: int) -> PortfolioProfile:
    prof = db.scalar(select(PortfolioProfile).where(PortfolioProfile.user_id == user_id))
    if not prof:
        prof = PortfolioProfile(user_id=user_id, is_public=True, skills=[])
        db.add(prof)
        db.commit()
        db.refresh(prof)
    return prof


@router.get("/settings")
def get_portfolio_settings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prof = _get_or_create_profile(db, current_user.id)
    return {
        "is_public": prof.is_public,
        "headline": prof.headline,
        "github_username": prof.github_username,
        "website_url": prof.website_url,
        "skills": prof.skills,
        "share_path": f"/portfolio/public/{current_user.username}",
    }


@router.put("/settings")
def update_portfolio_settings(
    payload: PortfolioSettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prof = _get_or_create_profile(db, current_user.id)
    prof.is_public = payload.is_public
    prof.headline = payload.headline.strip()
    prof.github_username = payload.github_username.strip().lstrip("@")
    prof.website_url = payload.website_url.strip()
    prof.skills = [s.strip() for s in payload.skills if s.strip()]
    prof.updated_at = datetime.now(UTC)
    db.add(prof)
    db.commit()
    db.refresh(prof)
    return {
        "is_public": prof.is_public,
        "headline": prof.headline,
        "github_username": prof.github_username,
        "website_url": prof.website_url,
        "skills": prof.skills,
        "share_path": f"/portfolio/public/{current_user.username}",
    }


@router.get("/public/{username}")
def get_public_portfolio(
    username: str,
    viewer: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    user = db.scalar(select(User).where(User.username == username))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    prof = _get_or_create_profile(db, user.id)
    if not prof.is_public and (not viewer or viewer.id != user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This portfolio is private")

    passed_challenges = db.execute(
        select(Challenge.id, Challenge.title, Challenge.category, Submission.score, Submission.submitted_at)
        .join(Challenge, Challenge.id == Submission.challenge_id)
        .where(Submission.user_id == user.id, Submission.passed.is_(True))
        .order_by(desc(Submission.submitted_at))
        .limit(20)
    ).all()

    team_ids = list(db.scalars(select(TeamMember.team_id).where(TeamMember.user_id == user.id)).all())
    tournament_wins = (
        list(db.scalars(select(Tournament).where(Tournament.winner_team_id.in_(team_ids))).all())
        if team_ids
        else []
    )

    certs = list(
        db.scalars(
            select(Certificate).where(Certificate.user_id == user.id).order_by(desc(Certificate.issued_at))
        ).all()
    )
    badges = db.execute(
        select(Badge.code, Badge.name, Badge.description)
        .join(UserBadge, UserBadge.badge_id == Badge.id)
        .where(UserBadge.user_id == user.id)
    ).all()

    return {
        "username": user.username,
        "full_name": user.full_name,
        "xp": user.xp,
        "level": user.level,
        "streak_days": user.streak_days,
        "is_public": prof.is_public,
        "headline": prof.headline,
        "github_username": prof.github_username,
        "github_url": f"https://github.com/{prof.github_username}" if prof.github_username else None,
        "website_url": prof.website_url or None,
        "skills": prof.skills,
        "verified_challenges": [
            {
                "challenge_id": c.id,
                "title": c.title,
                "category": c.category.value,
                "score": c.score,
                "submitted_at": c.submitted_at.isoformat(),
            }
            for c in passed_challenges
        ],
        "tournament_wins": [{"id": t.id, "title": t.title} for t in tournament_wins],
        "certificates": [
            {
                "id": c.id,
                "title": c.title,
                "verification_code": c.verification_code,
                "issued_at": c.issued_at.isoformat(),
            }
            for c in certs
        ],
        "badges": [{"code": b.code, "name": b.name, "description": b.description} for b in badges],
    }


class EndorseSkillRequest(BaseModel):
    skill: str = Field(min_length=1, max_length=60)


@router.post("/public/{username}/endorse-skill")
def endorse_public_skill(
    username: str,
    payload: EndorseSkillRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target = db.scalar(select(User).where(User.username == username))
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if target.id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot endorse your own skill")
    prof = _get_or_create_profile(db, target.id)
    if not prof.is_public:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Portfolio is private")
    skill_norm = payload.skill.strip()
    if skill_norm.lower() not in {s.lower() for s in (prof.skills or [])}:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not listed on portfolio")
    db.add(
        AuditLog(
            user_id=current_user.id,
            action="portfolio.skill_endorsed",
            resource_type="user",
            resource_id=str(target.id),
            details={"skill": skill_norm},
        )
    )
    db.commit()
    return {"endorsed": True, "username": target.username, "skill": skill_norm}
