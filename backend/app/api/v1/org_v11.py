import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.challenge import Submission
from app.models.org_v11 import OrganizationDepartment, OrganizationInvitation
from app.models.org_v24 import OrganizationAuditLog, OrganizationTenantConfig
from app.models.organization import Organization, OrganizationMember, OrgMemberRole
from app.models.user import User, UserRole

router = APIRouter(prefix="/organizations", tags=["Organization Portal"])


class DepartmentCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str = ""
    head_user_id: int | None = None


class InvitationCreateRequest(BaseModel):
    invited_email: EmailStr
    role: OrgMemberRole = OrgMemberRole.MEMBER


class InvitationAcceptRequest(BaseModel):
    token: str = Field(min_length=8, max_length=64)


def _require_org_membership(
    db: Session,
    org_id: int,
    user: User,
    *,
    admin_only: bool = False,
) -> OrganizationMember | None:
    if not db.get(Organization, org_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")
    if user.role == UserRole.ADMIN:
        return None
    member = db.scalar(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == user.id,
        )
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Organization membership required")
    if admin_only and member.role not in (OrgMemberRole.OWNER, OrgMemberRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Organization admin or owner required")
    return member


@router.get("/{org_id}/departments")
def list_departments(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_membership(db, org_id, current_user)
    rows = db.scalars(
        select(OrganizationDepartment)
        .where(OrganizationDepartment.organization_id == org_id)
        .order_by(OrganizationDepartment.name.asc())
    ).all()
    return [
        {
            "id": d.id,
            "organization_id": d.organization_id,
            "name": d.name,
            "description": d.description,
            "head_user_id": d.head_user_id,
        }
        for d in rows
    ]


@router.post("/{org_id}/departments", status_code=status.HTTP_201_CREATED)
def create_department(
    org_id: int,
    payload: DepartmentCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_membership(db, org_id, current_user, admin_only=True)
    existing = db.scalar(
        select(OrganizationDepartment).where(
            OrganizationDepartment.organization_id == org_id,
            OrganizationDepartment.name == payload.name.strip(),
        )
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Department already exists")

    if payload.head_user_id is not None:
        head_member = db.scalar(
            select(OrganizationMember).where(
                OrganizationMember.organization_id == org_id,
                OrganizationMember.user_id == payload.head_user_id,
            )
        )
        if not head_member:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Department head must be a member of the organization",
            )

    dept = OrganizationDepartment(
        organization_id=org_id,
        name=payload.name.strip(),
        description=payload.description.strip(),
        head_user_id=payload.head_user_id,
    )
    db.add(dept)
    db.flush()
    db.add(
        OrganizationAuditLog(
            organization_id=org_id,
            actor_id=current_user.id,
            action="org.department.created",
            target_type="department",
            target_id=dept.id,
            details={"name": dept.name, "head_user_id": dept.head_user_id},
        )
    )
    db.commit()
    db.refresh(dept)
    return {"id": dept.id, "organization_id": dept.organization_id, "name": dept.name}


@router.get("/{org_id}/invitations")
def list_invitations(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_membership(db, org_id, current_user, admin_only=True)
    rows = db.scalars(
        select(OrganizationInvitation)
        .where(OrganizationInvitation.organization_id == org_id)
        .order_by(desc(OrganizationInvitation.created_at))
    ).all()
    return [
        {
            "id": inv.id,
            "invited_email": inv.invited_email,
            "role": inv.role.value,
            "status": inv.status,
            "token": inv.token,
            "created_at": inv.created_at.isoformat(),
        }
        for inv in rows
    ]


@router.post("/{org_id}/invitations", status_code=status.HTTP_201_CREATED)
def create_invitation(
    org_id: int,
    payload: InvitationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    actor_member = _require_org_membership(db, org_id, current_user, admin_only=True)
    if payload.role == OrgMemberRole.OWNER and current_user.role != UserRole.ADMIN and (
        not actor_member or actor_member.role != OrgMemberRole.OWNER
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only org owner can invite as owner")

    inv = OrganizationInvitation(
        organization_id=org_id,
        invited_email=payload.invited_email.lower(),
        role=payload.role,
        token=f"orginv_{secrets.token_hex(12)}",
        status="pending",
        invited_by=current_user.id,
    )
    db.add(inv)
    db.flush()
    db.add(
        OrganizationAuditLog(
            organization_id=org_id,
            actor_id=current_user.id,
            action="org.invitation.created",
            target_type="invitation",
            target_id=inv.id,
            details={"invited_email": inv.invited_email, "role": inv.role.value},
        )
    )
    db.commit()
    db.refresh(inv)
    return {
        "id": inv.id,
        "organization_id": inv.organization_id,
        "invited_email": inv.invited_email,
        "role": inv.role.value,
        "token": inv.token,
        "status": inv.status,
    }


@router.delete("/{org_id}/invitations/{invitation_id}")
def revoke_invitation(
    org_id: int,
    invitation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_membership(db, org_id, current_user, admin_only=True)
    inv = db.scalar(
        select(OrganizationInvitation).where(
            OrganizationInvitation.id == invitation_id,
            OrganizationInvitation.organization_id == org_id,
        )
    )
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invitation not found in organization")
    inv.status = "revoked"
    db.add(
        OrganizationAuditLog(
            organization_id=org_id,
            actor_id=current_user.id,
            action="org.invitation.revoked",
            target_type="invitation",
            target_id=inv.id,
            details={"invited_email": inv.invited_email},
        )
    )
    db.commit()
    return {"status": "revoked", "id": inv.id}


@router.post("/invitations/accept")
def accept_invitation(
    payload: InvitationAcceptRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    inv = db.scalar(select(OrganizationInvitation).where(OrganizationInvitation.token == payload.token.strip()))
    if not inv or inv.status != "pending":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Valid pending invitation not found")
    if inv.invited_email != current_user.email.lower():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invitation email does not match your account",
        )

    existing = db.scalar(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == inv.organization_id,
            OrganizationMember.user_id == current_user.id,
        )
    )
    if not existing:
        cfg = db.scalar(
            select(OrganizationTenantConfig).where(OrganizationTenantConfig.organization_id == inv.organization_id)
        )
        if cfg:
            member_count = db.scalar(
                select(func.count(OrganizationMember.id)).where(
                    OrganizationMember.organization_id == inv.organization_id
                )
            ) or 0
            if member_count >= cfg.max_members:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Organization member capacity reached",
                )
        db.add(OrganizationMember(organization_id=inv.organization_id, user_id=current_user.id, role=inv.role))

    inv.status = "accepted"
    db.add(inv)
    db.add(
        OrganizationAuditLog(
            organization_id=inv.organization_id,
            actor_id=current_user.id,
            action="org.invitation.accepted",
            target_type="invitation",
            target_id=inv.id,
            details={"role": inv.role.value},
        )
    )
    db.commit()
    return {"status": "accepted", "organization_id": inv.organization_id, "role": inv.role.value}


@router.get("/{org_id}/leaderboard")
def get_organization_leaderboard(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_membership(db, org_id, current_user)
    rows = db.execute(
        select(User.id, User.username, User.xp, User.level, OrganizationMember.role)
        .join(OrganizationMember, OrganizationMember.user_id == User.id)
        .where(OrganizationMember.organization_id == org_id)
        .order_by(desc(User.xp), User.id.asc())
    ).all()
    return [
        {
            "rank": idx,
            "user_id": r.id,
            "username": r.username,
            "xp": r.xp,
            "level": r.level,
            "org_role": r.role.value,
        }
        for idx, r in enumerate(rows, start=1)
    ]


@router.get("/{org_id}/monitoring")
def get_participant_monitoring(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_org_membership(db, org_id, current_user, admin_only=True)
    members = db.execute(
        select(User.id, User.username, User.email, User.xp, User.streak_days)
        .join(OrganizationMember, OrganizationMember.user_id == User.id)
        .where(OrganizationMember.organization_id == org_id)
        .order_by(desc(User.xp))
    ).all()

    sub_stats = dict(
        db.execute(
            select(
                Submission.user_id,
                func.count(Submission.id),
            )
            .where(Submission.user_id.in_([m.id for m in members]))
            .group_by(Submission.user_id)
        ).all()
    ) if members else {}

    avg_scores = dict(
        db.execute(
            select(
                Submission.user_id,
                func.avg(Submission.score),
            )
            .where(Submission.user_id.in_([m.id for m in members]))
            .group_by(Submission.user_id)
        ).all()
    ) if members else {}

    return {
        "organization_id": org_id,
        "participants": [
            {
                "user_id": m.id,
                "username": m.username,
                "email": m.email,
                "xp": m.xp,
                "streak_days": m.streak_days,
                "submissions_count": int(sub_stats.get(m.id, 0)),
                "average_score": round(float(avg_scores[m.id]), 2) if m.id in avg_scores and avg_scores[m.id] is not None else 0.0,
            }
            for m in members
        ],
    }
