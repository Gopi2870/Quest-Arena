import re
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.challenge import Challenge, Submission
from app.models.organization import Organization, OrganizationMember, OrgMemberRole
from app.models.user import User
from app.schemas.challenge import ChallengeCreate, ChallengeOut

router = APIRouter(prefix="/organizations", tags=["Organizations"])


class OrgCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str = ""


class OrgJoinRequest(BaseModel):
    invite_code: str


class OrgOut(BaseModel):
    id: int
    name: str
    slug: str
    description: str
    invite_code: str
    owner_id: int
    is_verified: bool
    created_at: datetime

    model_config = {"from_attributes": True}


def _require_org_member(db: Session, org_id: int, user_id: int) -> OrganizationMember:
    member = db.scalar(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == user_id,
        )
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Organization membership required")
    return member


@router.post("", response_model=OrgOut, status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrgCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if db.scalar(select(Organization).where(Organization.name == payload.name)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Organization name already exists")

    slug_base = re.sub(r"[^a-z0-9]+", "-", payload.name.lower()).strip("-") or "org"
    org = Organization(
        name=payload.name,
        slug=f"{slug_base[:150]}-{uuid.uuid4().hex[:6]}",
        description=payload.description,
        invite_code=f"ORG-{uuid.uuid4().hex[:8].upper()}",
        owner_id=current_user.id,
    )
    db.add(org)
    db.flush()
    db.add(OrganizationMember(organization_id=org.id, user_id=current_user.id, role=OrgMemberRole.OWNER))
    db.commit()
    db.refresh(org)
    return org


@router.get("/my", response_model=list[OrgOut])
def my_organizations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = (
        select(Organization)
        .join(OrganizationMember, OrganizationMember.organization_id == Organization.id)
        .where(OrganizationMember.user_id == current_user.id)
        .order_by(Organization.created_at.desc())
    )
    return list(db.scalars(stmt).all())


@router.post("/join", response_model=OrgOut)
def join_organization(
    payload: OrgJoinRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org = db.scalar(select(Organization).where(Organization.invite_code == payload.invite_code.strip().upper()))
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid organization invite code")
    existing = db.scalar(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == org.id,
            OrganizationMember.user_id == current_user.id,
        )
    )
    if not existing:
        db.add(OrganizationMember(organization_id=org.id, user_id=current_user.id, role=OrgMemberRole.MEMBER))
        db.commit()
    return org


@router.get("/{org_id}/challenges", response_model=list[ChallengeOut])
def list_org_challenges(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_member(db, org_id, current_user.id)
    stmt = select(Challenge).where(Challenge.organization_id == org_id).order_by(Challenge.created_at.desc())
    return list(db.scalars(stmt).all())


@router.post("/{org_id}/challenges", response_model=ChallengeOut, status_code=status.HTTP_201_CREATED)
def create_org_challenge(
    org_id: int,
    payload: ChallengeCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    member = _require_org_member(db, org_id, current_user.id)
    if member.role not in (OrgMemberRole.OWNER, OrgMemberRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Org admin or owner required")

    slug_base = re.sub(r"[^a-z0-9]+", "-", payload.title.lower()).strip("-") or "org-challenge"
    ch = Challenge(
        title=payload.title,
        slug=f"{slug_base[:180]}-{uuid.uuid4().hex[:8]}",
        description=payload.description,
        category=payload.category,
        difficulty=payload.difficulty,
        status=payload.status,
        xp_reward=payload.xp_reward,
        time_limit_minutes=payload.time_limit_minutes,
        max_attempts=payload.max_attempts,
        is_private=True,
        organization_id=org_id,
        config=payload.config,
        creator_id=current_user.id,
    )
    db.add(ch)
    db.commit()
    db.refresh(ch)
    return ch


@router.get("/{org_id}/analytics")
def get_org_analytics(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_member(db, org_id, current_user.id)
    member_count = db.scalar(
        select(func.count(OrganizationMember.id)).where(OrganizationMember.organization_id == org_id)
    ) or 0

    org_challenge_ids = list(db.scalars(select(Challenge.id).where(Challenge.organization_id == org_id)).all())
    if org_challenge_ids:
        total_subs = db.scalar(
            select(func.count(Submission.id)).where(Submission.challenge_id.in_(org_challenge_ids))
        ) or 0
        passed_subs = db.scalar(
            select(func.count(Submission.id)).where(
                Submission.challenge_id.in_(org_challenge_ids), Submission.passed.is_(True)
            )
        ) or 0
    else:
        total_subs = 0
        passed_subs = 0

    pass_rate = round((passed_subs / total_subs) * 100.0, 1) if total_subs > 0 else 0.0
    top_members = list(
        db.scalars(
            select(User)
            .join(OrganizationMember, OrganizationMember.user_id == User.id)
            .where(OrganizationMember.organization_id == org_id)
            .order_by(User.xp.desc())
            .limit(5)
        ).all()
    )

    return {
        "organization_id": org_id,
        "member_count": int(member_count),
        "private_challenges_count": len(org_challenge_ids),
        "total_submissions": int(total_subs),
        "passed_submissions": int(passed_subs),
        "pass_rate_percent": pass_rate,
        "top_performers": [{"username": u.username, "xp": u.xp, "level": u.level} for u in top_members],
    }
