from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import desc, func, select, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import require_roles
from app.models.audit import AuditLog
from app.models.auth_ext import LoginHistory
from app.models.challenge import Challenge, ChallengeStatus
from app.models.organization import Organization
from app.models.user import User, UserRole
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/admin", tags=["Super Admin & Platform"])


class RoleUpdateRequest(BaseModel):
    role: UserRole


class OrgVerifyRequest(BaseModel):
    is_verified: bool


@router.get("/security/events")
def get_security_events(
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    recent_audit = db.scalars(
        select(AuditLog).order_by(desc(AuditLog.created_at)).limit(40)
    ).all()

    window_start = datetime.now(UTC) - timedelta(minutes=15)
    failed_bursts = db.execute(
        select(LoginHistory.email, func.count(LoginHistory.id).label("attempts"))
        .where(LoginHistory.status == "failed", LoginHistory.created_at >= window_start)
        .group_by(LoginHistory.email)
        .having(func.count(LoginHistory.id) >= 3)
    ).all()

    return {
        "abuse_alerts": [
            {"email": email, "failed_attempts_15m": int(attempts), "severity": "high" if attempts >= 5 else "medium"}
            for email, attempts in failed_bursts
        ],
        "recent_events": [
            {
                "id": e.id,
                "action": e.action,
                "resource_type": e.resource_type,
                "resource_id": e.resource_id,
                "user_id": e.user_id,
                "ip_address": e.ip_address,
                "created_at": e.created_at.isoformat(),
            }
            for e in recent_audit
        ],
    }


@router.post("/moderation/challenges/{challenge_id}/archive")
def archive_challenge_moderation(
    challenge_id: int,
    request: Request,
    admin_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    ch = db.get(Challenge, challenge_id)
    if not ch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    ch.status = ChallengeStatus.ARCHIVED
    db.add(ch)
    record_audit_event(
        db,
        action="admin.challenge_archived",
        resource_type="challenge",
        resource_id=challenge_id,
        user_id=admin_user.id,
        request=request,
    )
    db.commit()
    return {"challenge_id": ch.id, "status": ch.status.value}


@router.post("/moderation/organizations/{org_id}/verify")
def verify_organization_moderation(
    org_id: int,
    payload: OrgVerifyRequest,
    request: Request,
    admin_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    org = db.get(Organization, org_id)
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")
    org.is_verified = payload.is_verified
    db.add(org)
    record_audit_event(
        db,
        action="admin.organization_verified",
        resource_type="organization",
        resource_id=org_id,
        user_id=admin_user.id,
        request=request,
        details={"is_verified": payload.is_verified},
    )
    db.commit()
    return {"organization_id": org.id, "is_verified": org.is_verified}


@router.post("/moderation/users/{user_id}/role")
def update_user_role_moderation(
    user_id: int,
    payload: RoleUpdateRequest,
    request: Request,
    admin_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    user.role = payload.role
    db.add(user)
    record_audit_event(
        db,
        action="admin.user_role_updated",
        resource_type="user",
        resource_id=user_id,
        user_id=admin_user.id,
        request=request,
        details={"role": payload.role.value},
    )
    db.commit()
    return {"user_id": user.id, "role": user.role.value}


@router.get("/health/operational")
def get_operational_health(
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    settings = get_settings()
    return {
        "status": "healthy" if db_ok else "degraded",
        "database_connected": db_ok,
        "environment": settings.APP_ENV,
        "providers": {
            "sandbox": settings.SANDBOX_PROVIDER,
            "ai": settings.AI_PROVIDER,
            "billing": settings.BILLING_PROVIDER,
        },
    }
