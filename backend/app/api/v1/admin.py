import csv
import io

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from pydantic import BaseModel
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models.audit import AuditLog
from app.models.billing import Invoice
from app.models.challenge import Challenge, Submission
from app.models.organization import Organization
from app.models.platform import FeatureFlag
from app.models.user import User, UserRole
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/admin", tags=["Super Admin & Platform"])


class FeatureFlagUpdate(BaseModel):
    enabled: bool
    description: str = ""


class UserStatusRequest(BaseModel):
    is_active: bool


class UserRoleUpdateRequest(BaseModel):
    role: UserRole


@router.get("/metrics")
def get_platform_metrics(
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    return {
        "users_count": int(db.scalar(select(func.count(User.id))) or 0),
        "challenges_count": int(db.scalar(select(func.count(Challenge.id))) or 0),
        "submissions_count": int(db.scalar(select(func.count(Submission.id))) or 0),
        "organizations_count": int(db.scalar(select(func.count(Organization.id))) or 0),
        "revenue_cents": int(db.scalar(select(func.sum(Invoice.amount_cents))) or 0),
        "audit_events_count": int(db.scalar(select(func.count(AuditLog.id))) or 0),
    }


@router.get("/feature-flags")
def list_feature_flags(
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    return list(db.scalars(select(FeatureFlag).order_by(FeatureFlag.key.asc())).all())


@router.put("/feature-flags/{key}")
def upsert_feature_flag(
    key: str,
    payload: FeatureFlagUpdate,
    request: Request,
    admin_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    flag = db.scalar(select(FeatureFlag).where(FeatureFlag.key == key))
    if not flag:
        flag = FeatureFlag(key=key, enabled=payload.enabled, description=payload.description)
    else:
        flag.enabled = payload.enabled
        if payload.description:
            flag.description = payload.description
    db.add(flag)
    record_audit_event(
        db,
        action="platform.feature_flag_updated",
        resource_type="feature_flag",
        resource_id=key,
        user_id=admin_user.id,
        request=request,
        details={"enabled": payload.enabled},
    )
    db.commit()
    db.refresh(flag)
    return flag


@router.get("/feature-flags/{key}/check")
def check_feature_flag(key: str, db: Session = Depends(get_db)):
    flag = db.scalar(select(FeatureFlag).where(FeatureFlag.key == key))
    return {"key": key, "enabled": bool(flag.enabled) if flag else False}


@router.delete("/feature-flags/{key}", status_code=status.HTTP_204_NO_CONTENT)
def delete_feature_flag(
    key: str,
    request: Request,
    admin_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    flag = db.scalar(select(FeatureFlag).where(FeatureFlag.key == key))
    if not flag:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feature flag not found")
    db.delete(flag)
    record_audit_event(
        db,
        action="platform.feature_flag_deleted",
        resource_type="feature_flag",
        resource_id=key,
        user_id=admin_user.id,
        request=request,
        details={},
    )
    db.commit()


@router.post("/users/{user_id}/status")
def set_user_active_status(
    user_id: int,
    payload: UserStatusRequest,
    request: Request,
    admin_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    target.is_active = payload.is_active
    db.add(target)
    record_audit_event(
        db,
        action="user.status_updated",
        resource_type="user",
        resource_id=target.id,
        user_id=admin_user.id,
        request=request,
        details={"is_active": payload.is_active},
    )
    db.commit()
    return {"id": target.id, "is_active": target.is_active}


@router.post("/users/{user_id}/role")
def update_user_role(
    user_id: int,
    payload: UserRoleUpdateRequest,
    request: Request,
    admin_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    if user_id == admin_user.id and payload.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot demote your own admin role")
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    old_role = target.role.value
    target.role = payload.role
    db.add(target)
    record_audit_event(
        db,
        action="platform.user_role_updated",
        resource_type="user",
        resource_id=str(target.id),
        user_id=admin_user.id,
        request=request,
        details={"old_role": old_role, "new_role": payload.role.value},
    )
    db.commit()
    return {"id": target.id, "role": target.role.value}


@router.get("/audit-logs/export")
def export_audit_logs_csv(
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    rows = list(db.scalars(select(AuditLog).order_by(desc(AuditLog.created_at)).limit(500)).all())
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "user_id", "action", "resource_type", "resource_id", "created_at"])
    for ev in rows:
        writer.writerow([ev.id, ev.user_id, ev.action, ev.resource_type, ev.resource_id, ev.created_at.isoformat()])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="questarena_audit_logs.csv"'},
    )


@router.get("/audit-logs")
def list_audit_logs(
    action_prefix: str | None = Query(default=None, max_length=80),
    resource_type: str | None = Query(default=None, max_length=64),
    user_id: int | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    stmt = select(AuditLog)
    count_stmt = select(func.count(AuditLog.id))
    if action_prefix:
        stmt = stmt.where(AuditLog.action.ilike(f"{action_prefix.strip()}%"))
        count_stmt = count_stmt.where(AuditLog.action.ilike(f"{action_prefix.strip()}%"))
    if resource_type:
        stmt = stmt.where(AuditLog.resource_type == resource_type.strip())
        count_stmt = count_stmt.where(AuditLog.resource_type == resource_type.strip())
    if user_id is not None:
        stmt = stmt.where(AuditLog.user_id == user_id)
        count_stmt = count_stmt.where(AuditLog.user_id == user_id)

    total = int(db.scalar(count_stmt) or 0)
    rows = list(db.scalars(stmt.order_by(desc(AuditLog.created_at)).offset(offset).limit(limit)).all())
    return {
        "total": total,
        "items": [
            {
                "id": r.id,
                "user_id": r.user_id,
                "action": r.action,
                "resource_type": r.resource_type,
                "resource_id": r.resource_id,
                "details": r.details,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ],
    }


@router.get("/users/summary")
def get_admin_users_summary(
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    total_users = int(db.scalar(select(func.count(User.id))) or 0)
    active_users = int(db.scalar(select(func.count(User.id)).where(User.is_active.is_(True))) or 0)
    verified_users = int(db.scalar(select(func.count(User.id)).where(User.email_verified.is_(True))) or 0)
    role_rows = db.execute(select(User.role, func.count(User.id)).group_by(User.role)).all()
    by_role = {role.value: int(cnt) for role, cnt in role_rows}
    return {
        "total_users": total_users,
        "active_users": active_users,
        "inactive_users": total_users - active_users,
        "verified_users": verified_users,
        "by_role": by_role,
    }
