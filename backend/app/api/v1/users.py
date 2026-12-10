import hashlib
import secrets
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, hash_password, require_roles, verify_password
from app.models.audit import AuditLog
from app.models.auth_ext import UserAPIKey, UserSession
from app.models.gamification import UserBadge
from app.models.user import User, UserRole
from app.services.audit_service import record_audit_event

router = APIRouter(tags=["Users, Sessions & Audit"])


class PublicProfileOut(BaseModel):
    id: int
    username: str
    full_name: str
    bio: str
    role: UserRole
    xp: int
    level: int
    streak_days: int
    badges_count: int
    created_at: datetime


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class SessionOut(BaseModel):
    id: int
    ip_address: str
    user_agent: str
    is_revoked: bool
    created_at: datetime
    expires_at: datetime

    model_config = {"from_attributes": True}


class APIKeyCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    scopes: list[str] = Field(default_factory=lambda: ["read"])


class APIKeyOut(BaseModel):
    id: int
    name: str
    key_prefix: str
    scopes: list[str]
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class APIKeyCreatedOut(APIKeyOut):
    raw_key: str


class RoleUpdateRequest(BaseModel):
    role: UserRole


class AuditLogOut(BaseModel):
    id: int
    user_id: int | None
    action: str
    resource_type: str
    resource_id: str
    ip_address: str
    details: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("/users/me/sessions", response_model=list[SessionOut])
def list_my_sessions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = (
        select(UserSession)
        .where(UserSession.user_id == current_user.id)
        .order_by(UserSession.created_at.desc())
        .limit(20)
    )
    return list(db.scalars(stmt).all())


@router.post("/users/me/sessions/cleanup-expired")
def cleanup_expired_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Remove expired session records for the authenticated user."""
    now = datetime.now(UTC)
    res = db.execute(
        delete(UserSession).where(
            UserSession.user_id == current_user.id,
            UserSession.expires_at < now,
        )
    )
    db.commit()
    return {"deleted": int(res.rowcount or 0)}


@router.post("/users/me/sessions/{session_id}/revoke", response_model=SessionOut)
def revoke_session(
    session_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sess = db.get(UserSession, session_id)
    if not sess or sess.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    sess.is_revoked = True
    db.add(sess)
    record_audit_event(
        db,
        action="session.revoke",
        resource_type="user_session",
        resource_id=sess.id,
        user_id=current_user.id,
        request=request,
    )
    db.commit()
    db.refresh(sess)
    return sess


@router.post("/users/me/sessions/revoke-all")
def revoke_all_sessions(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.execute(
        update(UserSession).where(UserSession.user_id == current_user.id).values(is_revoked=True)
    )
    record_audit_event(
        db,
        action="session.revoke_all",
        resource_type="user",
        resource_id=current_user.id,
        user_id=current_user.id,
        request=request,
    )
    db.commit()
    return {"status": "all_revoked"}


@router.post("/users/me/change-password")
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
    if payload.new_password == payload.current_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must differ from current password",
        )
    current_user.hashed_password = hash_password(payload.new_password)
    db.add(current_user)
    db.execute(
        update(UserSession)
        .where(UserSession.user_id == current_user.id, UserSession.is_revoked.is_(False))
        .values(is_revoked=True)
    )
    record_audit_event(
        db,
        action="auth.password_changed",
        resource_type="user",
        resource_id=current_user.id,
        user_id=current_user.id,
        request=request,
    )
    db.commit()
    return {"status": "password_updated"}


@router.get("/users/me/api-keys", response_model=list[APIKeyOut])
def list_api_keys(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = (
        select(UserAPIKey)
        .where(UserAPIKey.user_id == current_user.id, UserAPIKey.is_active.is_(True))
        .order_by(UserAPIKey.created_at.desc())
    )
    return list(db.scalars(stmt).all())


ALLOWED_API_KEY_SCOPES = {"read", "write", "submit", "submissions", "analytics"}


@router.post("/users/me/api-keys", response_model=APIKeyCreatedOut, status_code=status.HTTP_201_CREATED)
def create_api_key(
    payload: APIKeyCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    invalid_scopes = [s for s in payload.scopes if s not in ALLOWED_API_KEY_SCOPES]
    if not payload.scopes or invalid_scopes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported API key scopes: {invalid_scopes}",
        )
    active_count = (
        db.scalar(
            select(func.count(UserAPIKey.id)).where(
                UserAPIKey.user_id == current_user.id,
                UserAPIKey.is_active.is_(True),
            )
        )
        or 0
    )
    if active_count >= 10:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Maximum active API keys (10) reached")
    raw_secret = f"qa_live_{secrets.token_urlsafe(24)}"
    key_prefix = raw_secret[:12]
    key_hash = hashlib.sha256(raw_secret.encode("utf-8")).hexdigest()
    api_key = UserAPIKey(
        user_id=current_user.id,
        name=payload.name,
        key_prefix=key_prefix,
        key_hash=key_hash,
        scopes=payload.scopes,
    )
    db.add(api_key)
    db.flush()
    record_audit_event(
        db,
        action="api_key.create",
        resource_type="user_api_key",
        resource_id=api_key.id,
        user_id=current_user.id,
        request=request,
        details={"name": payload.name},
    )
    db.commit()
    db.refresh(api_key)
    return APIKeyCreatedOut(
        **APIKeyOut.model_validate(api_key).model_dump(),
        raw_key=raw_secret,
    )


@router.delete("/users/me/api-keys/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_api_key(
    key_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    api_key = db.get(UserAPIKey, key_id)
    if not api_key or api_key.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API key not found")
    api_key.is_active = False
    db.add(api_key)
    record_audit_event(
        db,
        action="api_key.revoke",
        resource_type="user_api_key",
        resource_id=api_key.id,
        user_id=current_user.id,
        request=request,
    )
    db.commit()


@router.get("/users/me/security-activity")
def get_my_security_activity(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    events = list(
        db.scalars(
            select(AuditLog)
            .where(AuditLog.user_id == current_user.id)
            .order_by(AuditLog.created_at.desc())
            .limit(25)
        ).all()
    )
    active_sessions = (
        db.scalar(
            select(func.count(UserSession.id)).where(
                UserSession.user_id == current_user.id,
                UserSession.is_revoked.is_(False),
            )
        )
        or 0
    )
    active_keys = (
        db.scalar(
            select(func.count(UserAPIKey.id)).where(
                UserAPIKey.user_id == current_user.id,
                UserAPIKey.is_active.is_(True),
            )
        )
        or 0
    )
    return {
        "active_sessions": int(active_sessions),
        "active_api_keys": int(active_keys),
        "events": [
            {
                "id": ev.id,
                "action": ev.action,
                "resource_type": ev.resource_type,
                "created_at": ev.created_at.isoformat(),
            }
            for ev in events
        ],
    }


@router.get("/users/{username}", response_model=PublicProfileOut)
def get_public_profile(username: str, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == username, User.is_active.is_(True)))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    badges_count = db.scalar(select(func.count(UserBadge.id)).where(UserBadge.user_id == user.id)) or 0
    return PublicProfileOut(
        id=user.id,
        username=user.username,
        full_name=user.full_name,
        bio=user.bio,
        role=user.role,
        xp=user.xp,
        level=user.level,
        streak_days=user.streak_days,
        badges_count=int(badges_count),
        created_at=user.created_at,
    )


@router.patch("/users/{user_id}/role")
def update_user_role(
    user_id: int,
    payload: RoleUpdateRequest,
    request: Request,
    admin_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    old_role = target.role.value
    target.role = payload.role
    db.add(target)
    record_audit_event(
        db,
        action="user.role_updated",
        resource_type="user",
        resource_id=target.id,
        user_id=admin_user.id,
        request=request,
        details={"old_role": old_role, "new_role": payload.role.value},
    )
    db.commit()
    return {"id": target.id, "role": target.role.value}


@router.get("/audit-logs", response_model=list[AuditLogOut])
def list_audit_logs(
    action: str | None = None,
    resource_type: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    stmt = select(AuditLog)
    if action:
        stmt = stmt.where(AuditLog.action == action)
    if resource_type:
        stmt = stmt.where(AuditLog.resource_type == resource_type)
    return list(db.scalars(stmt.order_by(AuditLog.created_at.desc()).limit(limit)).all())
