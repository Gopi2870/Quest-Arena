import csv
import io
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.org_v24 import (
    AssessmentCampaign,
    OrganizationAuditLog,
    OrganizationTenantConfig,
)
from app.models.organization import Organization, OrganizationMember, OrgMemberRole
from app.models.user import User, UserRole

router = APIRouter(prefix="/organizations/v2", tags=["Organizations Enterprise"])


def _require_org_admin(db: Session, org_id: int, user: User) -> Organization:
    org = db.get(Organization, org_id)
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")
    if user.role == UserRole.ADMIN or org.owner_id == user.id:
        return org
    membership = db.scalar(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == user.id,
        )
    )
    if not membership or membership.role != OrgMemberRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Organization admin access required")
    return org


class BulkOnboardRequest(BaseModel):
    emails: list[str] = Field(min_length=1, max_length=200)
    role: OrgMemberRole = OrgMemberRole.MEMBER


class CampaignCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(default="", max_length=2000)
    challenge_ids: list[int] = Field(default_factory=list)
    cohort_id: int | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None


class TenantConfigUpdateRequest(BaseModel):
    max_members: int = Field(default=250, ge=5, le=100000)
    allow_public_profile_export: bool = True
    sso_domain: str = Field(default="", max_length=160)
    custom_branding: dict = Field(default_factory=dict)


@router.post("/{org_id}/bulk-onboard")
def bulk_onboard_members(
    org_id: int,
    payload: BulkOnboardRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Attach multiple existing users by email into the organization with audit logging."""
    _require_org_admin(db, org_id, current_user)
    added: list[str] = []
    already_member: list[str] = []
    not_found: list[str] = []

    for raw_email in payload.emails:
        email = raw_email.strip().lower()
        target_user = db.scalar(select(User).where(User.email == email))
        if not target_user:
            not_found.append(email)
            continue
        existing = db.scalar(
            select(OrganizationMember).where(
                OrganizationMember.organization_id == org_id,
                OrganizationMember.user_id == target_user.id,
            )
        )
        if existing:
            already_member.append(email)
            continue
        db.add(OrganizationMember(organization_id=org_id, user_id=target_user.id, role=payload.role))
        added.append(email)

    db.add(
        OrganizationAuditLog(
            organization_id=org_id,
            actor_id=current_user.id,
            action="org.bulk_onboard",
            target_type="member_batch",
            details={"added_count": len(added), "not_found_count": len(not_found)},
        )
    )
    db.commit()
    return {"added": added, "already_member": already_member, "not_found": not_found}


@router.post("/{org_id}/campaigns", status_code=status.HTTP_201_CREATED)
def create_assessment_campaign(
    org_id: int,
    payload: CampaignCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_admin(db, org_id, current_user)
    campaign = AssessmentCampaign(
        organization_id=org_id,
        title=payload.title,
        description=payload.description,
        challenge_ids=payload.challenge_ids,
        cohort_id=payload.cohort_id,
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
        created_by_id=current_user.id,
    )
    db.add(campaign)
    db.flush()
    db.add(
        OrganizationAuditLog(
            organization_id=org_id,
            actor_id=current_user.id,
            action="org.campaign.created",
            target_type="campaign",
            target_id=campaign.id,
            details={"title": campaign.title},
        )
    )
    db.commit()
    db.refresh(campaign)
    return {
        "id": campaign.id,
        "organization_id": campaign.organization_id,
        "title": campaign.title,
        "status": campaign.status,
        "challenge_ids": campaign.challenge_ids,
    }


@router.get("/{org_id}/campaigns")
def list_assessment_campaigns(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_admin(db, org_id, current_user)
    rows = db.scalars(
        select(AssessmentCampaign)
        .where(AssessmentCampaign.organization_id == org_id)
        .order_by(AssessmentCampaign.created_at.desc())
    ).all()
    return [
        {
            "id": c.id,
            "title": c.title,
            "description": c.description,
            "status": c.status,
            "challenge_ids": c.challenge_ids,
        }
        for c in rows
    ]


@router.get("/{org_id}/config")
def get_tenant_config(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_admin(db, org_id, current_user)
    cfg = db.scalar(select(OrganizationTenantConfig).where(OrganizationTenantConfig.organization_id == org_id))
    if not cfg:
        return {
            "organization_id": org_id,
            "max_members": 250,
            "allow_public_profile_export": True,
            "sso_domain": "",
            "custom_branding": {},
        }
    return {
        "organization_id": cfg.organization_id,
        "max_members": cfg.max_members,
        "allow_public_profile_export": cfg.allow_public_profile_export,
        "sso_domain": cfg.sso_domain,
        "custom_branding": cfg.custom_branding,
    }


@router.put("/{org_id}/config")
def update_tenant_config(
    org_id: int,
    payload: TenantConfigUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_admin(db, org_id, current_user)
    cfg = db.scalar(select(OrganizationTenantConfig).where(OrganizationTenantConfig.organization_id == org_id))
    if not cfg:
        cfg = OrganizationTenantConfig(organization_id=org_id, **payload.model_dump())
        db.add(cfg)
    else:
        cfg.max_members = payload.max_members
        cfg.allow_public_profile_export = payload.allow_public_profile_export
        cfg.sso_domain = payload.sso_domain
        cfg.custom_branding = payload.custom_branding
        cfg.updated_at = datetime.now(UTC)

    db.add(
        OrganizationAuditLog(
            organization_id=org_id,
            actor_id=current_user.id,
            action="org.config.updated",
            target_type="tenant_config",
            details={"max_members": payload.max_members, "sso_domain": payload.sso_domain},
        )
    )
    db.commit()
    return {
        "organization_id": org_id,
        "max_members": cfg.max_members,
        "allow_public_profile_export": cfg.allow_public_profile_export,
        "sso_domain": cfg.sso_domain,
        "custom_branding": cfg.custom_branding,
    }


@router.get("/{org_id}/audit-logs")
def list_org_audit_logs(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_admin(db, org_id, current_user)
    logs = db.scalars(
        select(OrganizationAuditLog)
        .where(OrganizationAuditLog.organization_id == org_id)
        .order_by(OrganizationAuditLog.created_at.desc())
        .limit(100)
    ).all()
    return [
        {
            "id": log.id,
            "actor_id": log.actor_id,
            "action": log.action,
            "target_type": log.target_type,
            "target_id": log.target_id,
            "details": log.details,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]


@router.get("/{org_id}/export.csv")
def export_org_members_csv(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Export tenant-scoped organization member XP and level summary as CSV."""
    _require_org_admin(db, org_id, current_user)
    rows = db.execute(
        select(User.id, User.username, User.email, User.xp, User.level, OrganizationMember.role)
        .join(OrganizationMember, OrganizationMember.user_id == User.id)
        .where(OrganizationMember.organization_id == org_id)
        .order_by(User.xp.desc())
    ).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["user_id", "username", "email", "xp", "level", "org_role"])
    for uid, username, email, xp, level, role in rows:
        writer.writerow([uid, username, email, xp, level, role.value if hasattr(role, "value") else role])

    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="org_{org_id}_members.csv"'},
    )
