from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.challenge import Challenge
from app.models.org_ext import CohortMember, OrganizationAnnouncement, OrganizationCohort
from app.models.organization import OrganizationMember, OrgMemberRole
from app.models.user import User

router = APIRouter(prefix="/organizations", tags=["Organization Cohorts & Announcements"])


class CohortCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str = ""


class CohortOut(BaseModel):
    id: int
    organization_id: int
    name: str
    description: str
    created_at: datetime

    model_config = {"from_attributes": True}


class CohortMemberAdd(BaseModel):
    user_id: int


class AnnouncementCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    body: str = Field(min_length=2, max_length=2000)


class AnnouncementOut(BaseModel):
    id: int
    organization_id: int
    author_id: int
    title: str
    body: str
    created_at: datetime

    model_config = {"from_attributes": True}


def _require_org_role(db: Session, org_id: int, user_id: int, admin_only: bool = False) -> OrganizationMember:
    member = db.scalar(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == user_id,
        )
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Organization membership required")
    if admin_only and member.role not in (OrgMemberRole.OWNER, OrgMemberRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Org admin or owner required")
    return member


@router.get("/{org_id}/cohorts", response_model=list[CohortOut])
def list_cohorts(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_role(db, org_id, current_user.id)
    stmt = (
        select(OrganizationCohort)
        .where(OrganizationCohort.organization_id == org_id)
        .order_by(OrganizationCohort.created_at.desc())
    )
    return list(db.scalars(stmt).all())


@router.post("/{org_id}/cohorts", response_model=CohortOut, status_code=status.HTTP_201_CREATED)
def create_cohort(
    org_id: int,
    payload: CohortCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_role(db, org_id, current_user.id, admin_only=True)
    cohort = OrganizationCohort(organization_id=org_id, name=payload.name, description=payload.description)
    db.add(cohort)
    db.commit()
    db.refresh(cohort)
    return cohort


@router.post("/{org_id}/cohorts/{cohort_id}/members", status_code=status.HTTP_201_CREATED)
def add_cohort_member(
    org_id: int,
    cohort_id: int,
    payload: CohortMemberAdd,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_role(db, org_id, current_user.id, admin_only=True)
    cohort = db.get(OrganizationCohort, cohort_id)
    if not cohort or cohort.organization_id != org_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cohort not found")
    org_member = db.scalar(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == payload.user_id,
        )
    )
    if not org_member:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User must be an organization member before joining a cohort",
        )
    existing = db.scalar(
        select(CohortMember).where(CohortMember.cohort_id == cohort_id, CohortMember.user_id == payload.user_id)
    )
    if not existing:
        db.add(CohortMember(cohort_id=cohort_id, user_id=payload.user_id))
        db.commit()
    return {"status": "added", "cohort_id": cohort_id, "user_id": payload.user_id}


@router.get("/{org_id}/cohorts/{cohort_id}/members")
def list_cohort_members(
    org_id: int,
    cohort_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_role(db, org_id, current_user.id)
    cohort = db.get(OrganizationCohort, cohort_id)
    if not cohort or cohort.organization_id != org_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cohort not found")
    rows = db.execute(
        select(User.id, User.username, User.xp)
        .join(CohortMember, CohortMember.user_id == User.id)
        .where(CohortMember.cohort_id == cohort_id)
        .order_by(User.xp.desc())
    ).all()
    return [{"user_id": r.id, "username": r.username, "xp": r.xp} for r in rows]


@router.delete("/{org_id}/cohorts/{cohort_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_cohort_member(
    org_id: int,
    cohort_id: int,
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_role(db, org_id, current_user.id, admin_only=True)
    cohort = db.get(OrganizationCohort, cohort_id)
    if not cohort or cohort.organization_id != org_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cohort not found")
    cm = db.scalar(
        select(CohortMember).where(CohortMember.cohort_id == cohort_id, CohortMember.user_id == user_id)
    )
    if not cm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cohort member not found")
    db.delete(cm)
    db.commit()


@router.get("/{org_id}/announcements", response_model=list[AnnouncementOut])
def list_announcements(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_role(db, org_id, current_user.id)
    stmt = (
        select(OrganizationAnnouncement)
        .where(OrganizationAnnouncement.organization_id == org_id)
        .order_by(OrganizationAnnouncement.created_at.desc())
    )
    return list(db.scalars(stmt).all())


@router.post("/{org_id}/announcements", response_model=AnnouncementOut, status_code=status.HTTP_201_CREATED)
def create_announcement(
    org_id: int,
    payload: AnnouncementCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_role(db, org_id, current_user.id, admin_only=True)
    ann = OrganizationAnnouncement(
        organization_id=org_id,
        author_id=current_user.id,
        title=payload.title,
        body=payload.body,
    )
    db.add(ann)
    db.commit()
    db.refresh(ann)
    return ann


@router.delete("/{org_id}/announcements/{announcement_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_announcement(
    org_id: int,
    announcement_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_role(db, org_id, current_user.id, admin_only=True)
    ann = db.scalar(
        select(OrganizationAnnouncement).where(
            OrganizationAnnouncement.id == announcement_id,
            OrganizationAnnouncement.organization_id == org_id,
        )
    )
    if not ann:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Announcement not found")
    db.delete(ann)
    db.commit()


@router.get("/{org_id}/summary")
def get_organization_summary(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_role(db, org_id, current_user.id)
    total_members = int(
        db.scalar(select(func.count(OrganizationMember.id)).where(OrganizationMember.organization_id == org_id)) or 0
    )
    total_cohorts = int(
        db.scalar(select(func.count(OrganizationCohort.id)).where(OrganizationCohort.organization_id == org_id)) or 0
    )
    total_announcements = int(
        db.scalar(
            select(func.count(OrganizationAnnouncement.id)).where(
                OrganizationAnnouncement.organization_id == org_id
            )
        )
        or 0
    )
    private_challenges = int(
        db.scalar(select(func.count(Challenge.id)).where(Challenge.organization_id == org_id)) or 0
    )
    role_rows = db.execute(
        select(OrganizationMember.role, func.count(OrganizationMember.id))
        .where(OrganizationMember.organization_id == org_id)
        .group_by(OrganizationMember.role)
    ).all()
    return {
        "organization_id": org_id,
        "total_members": total_members,
        "total_cohorts": total_cohorts,
        "total_announcements": total_announcements,
        "private_challenges": private_challenges,
        "members_by_role": {r.value: int(cnt) for r, cnt in role_rows},
    }


@router.get("/{org_id}/members/search")
def search_organization_members(
    org_id: int,
    q: str = Query(default="", max_length=100),
    role: OrgMemberRole | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_role(db, org_id, current_user.id)
    stmt = (
        select(OrganizationMember, User.username, User.full_name)
        .join(User, User.id == OrganizationMember.user_id)
        .where(OrganizationMember.organization_id == org_id)
    )
    if role is not None:
        stmt = stmt.where(OrganizationMember.role == role)
    if q.strip():
        needle = f"%{q.strip()}%"
        stmt = stmt.where(or_(User.username.ilike(needle), User.full_name.ilike(needle)))
    rows = db.execute(stmt.order_by(User.username.asc())).all()
    return [
        {
            "user_id": m.user_id,
            "username": username,
            "full_name": full_name,
            "role": m.role.value,
        }
        for m, username, full_name in rows
    ]
