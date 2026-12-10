import re
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.core.security_audit import validate_safe_external_url, validate_upload_metadata
from app.models.audit import AuditLog
from app.models.auth_ext import UserAPIKey, UserMFA, UserSession
from app.models.user import User, UserRole

router = APIRouter(prefix="/security/v2", tags=["Security & Abuse Prevention"])


class UploadValidateRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    mime_type: str = Field(min_length=3, max_length=100)
    size_bytes: int = Field(ge=0)


class UrlValidateRequest(BaseModel):
    url: str = Field(min_length=4, max_length=1000)


class TextScanRequest(BaseModel):
    content: str = Field(min_length=1, max_length=20000)


_SECRET_PATTERNS = [
    ("aws_access_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("github_pat", re.compile(r"ghp_[A-Za-z0-9]{20,}")),
    ("private_key_block", re.compile(r"-----BEGIN (?:RSA |EC )?PRIVATE KEY-----")),
    ("xss_script_tag", re.compile(r"<\s*script\b", re.IGNORECASE)),
]


@router.post("/validate-upload")
def validate_upload(
    payload: UploadValidateRequest,
    _user: User = Depends(get_current_user),
):
    ok, reason = validate_upload_metadata(payload.filename, payload.mime_type, payload.size_bytes)
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=reason)
    return {"valid": True, "filename": payload.filename}


@router.post("/validate-webhook-url")
def validate_webhook_url(
    payload: UrlValidateRequest,
    _user: User = Depends(get_current_user),
):
    ok, reason = validate_safe_external_url(payload.url)
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=reason)
    return {"valid": True, "url": payload.url}


@router.get("/posture")
def get_security_posture(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
):
    settings = get_settings()
    cors_origins = settings.cors_origins_list
    return {
        "cors_wildcard_disabled": "*" not in cors_origins,
        "cors_origins_count": len(cors_origins),
        "jwt_secret_configured": len(settings.SECRET_KEY) >= 16,
        "security_headers_enabled": True,
        "ssrf_guard_enabled": True,
        "upload_allowlist_enabled": True,
    }


@router.post("/scan-text")
def scan_text_for_risks(
    payload: TextScanRequest,
    _user: User = Depends(get_current_user),
):
    findings = [label for label, pat in _SECRET_PATTERNS if pat.search(payload.content)]
    return {"safe": len(findings) == 0, "findings": findings}


@router.get("/events/summary")
def get_security_events_summary(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    since = datetime.now(UTC) - timedelta(hours=24)
    rows = db.execute(
        select(AuditLog.action, func.count(AuditLog.id))
        .where(AuditLog.created_at >= since)
        .group_by(AuditLog.action)
    ).all()
    by_action = {act: int(cnt) for act, cnt in rows}
    return {"window_hours": 24, "total_events": sum(by_action.values()), "by_action": by_action}


@router.get("/my-checklist")
def get_my_security_checklist(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(UTC)
    mfa = db.scalar(select(UserMFA).where(UserMFA.user_id == current_user.id))
    mfa_enabled = bool(mfa and mfa.is_enabled)
    active_sessions = int(
        db.scalar(
            select(func.count(UserSession.id)).where(
                UserSession.user_id == current_user.id,
                UserSession.is_revoked.is_(False),
                UserSession.expires_at > now,
            )
        )
        or 0
    )
    api_keys_count = int(
        db.scalar(select(func.count(UserAPIKey.id)).where(UserAPIKey.user_id == current_user.id)) or 0
    )
    email_verified = bool(current_user.email_verified)
    score = 40
    recommendations: list[str] = []
    if email_verified:
        score += 25
    else:
        recommendations.append("Verify your email address.")
    if mfa_enabled:
        score += 25
    else:
        recommendations.append("Enable TOTP multi-factor authentication.")
    if active_sessions <= 3:
        score += 10
    else:
        recommendations.append("Review and revoke unused active sessions.")

    return {
        "score": score,
        "email_verified": email_verified,
        "mfa_enabled": mfa_enabled,
        "active_sessions_count": active_sessions,
        "api_keys_count": api_keys_count,
        "recommendations": recommendations,
    }
