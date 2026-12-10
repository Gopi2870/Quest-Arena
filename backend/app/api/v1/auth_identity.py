import base64
import hashlib
import hmac
import secrets
import struct
import time
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import desc, func, select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user, hash_password, verify_password
from app.models.auth_ext import (
    EmailVerificationToken,
    LoginHistory,
    PasswordResetToken,
    UserMFA,
    UserSession,
)
from app.models.user import User
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def compute_totp(secret_b32: str, for_time: int | None = None, step: int = 30) -> str:
    """Compute a 6-digit RFC 6238 TOTP code from a base32 secret."""
    counter = int((for_time or time.time()) // step)
    key = base64.b32decode(secret_b32.upper() + "=" * ((8 - len(secret_b32) % 8) % 8))
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = (struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF) % 1_000_000
    return f"{code_int:06d}"


def verify_totp_code(secret_b32: str, code: str) -> bool:
    now = int(time.time())
    for drift in (-30, 0, 30):
        if hmac.compare_digest(compute_totp(secret_b32, for_time=now + drift), code.strip()):
            return True
    return False


class TokenConfirmRequest(BaseModel):
    token: str = Field(min_length=8, max_length=256)


class PasswordResetRequestBody(BaseModel):
    email: EmailStr


class PasswordResetConfirmBody(BaseModel):
    token: str = Field(min_length=8, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class MFACodeBody(BaseModel):
    code: str = Field(min_length=6, max_length=16)


class MFADisableBody(BaseModel):
    password: str = Field(min_length=1, max_length=128)


@router.post("/verify-email/request")
def request_email_verification(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.email_verified:
        return {"already_verified": True, "message": "Email is already verified."}

    raw_token = f"ev_{secrets.token_urlsafe(24)}"
    record = EmailVerificationToken(
        user_id=current_user.id,
        token_hash=_hash_token(raw_token),
        expires_at=datetime.now(UTC) + timedelta(hours=24),
    )
    db.add(record)
    record_audit_event(
        db,
        action="auth.verify_email_requested",
        resource_type="user",
        resource_id=current_user.id,
        user_id=current_user.id,
        request=request,
    )
    db.commit()
    settings = get_settings()
    payload = {"already_verified": False, "message": "Verification token generated."}
    if settings.APP_ENV != "production":
        payload["verification_token"] = raw_token
    return payload


@router.post("/verify-email/confirm")
def confirm_email_verification(
    payload: TokenConfirmRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    token_row = db.scalar(
        select(EmailVerificationToken).where(EmailVerificationToken.token_hash == _hash_token(payload.token))
    )
    if not token_row or token_row.is_used or _as_utc(token_row.expires_at) < datetime.now(UTC):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired verification token")

    user = db.get(User, token_row.user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    token_row.is_used = True
    user.email_verified = True
    db.add_all([token_row, user])
    record_audit_event(
        db,
        action="auth.email_verified",
        resource_type="user",
        resource_id=user.id,
        user_id=user.id,
        request=request,
    )
    db.commit()
    return {"email_verified": True, "user_id": user.id}


@router.post("/password-reset/request")
def request_password_reset(
    payload: PasswordResetRequestBody,
    request: Request,
    db: Session = Depends(get_db),
):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    settings = get_settings()
    response: dict = {"message": "If an account with that email exists, a reset token has been issued."}
    if not user:
        return response

    raw_token = f"pr_{secrets.token_urlsafe(24)}"
    reset_row = PasswordResetToken(
        user_id=user.id,
        token_hash=_hash_token(raw_token),
        expires_at=datetime.now(UTC) + timedelta(minutes=30),
    )
    db.add(reset_row)
    record_audit_event(
        db,
        action="auth.password_reset_requested",
        resource_type="user",
        resource_id=user.id,
        user_id=user.id,
        request=request,
    )
    db.commit()
    if settings.APP_ENV != "production":
        response["reset_token"] = raw_token
    return response


@router.post("/password-reset/confirm")
def confirm_password_reset(
    payload: PasswordResetConfirmBody,
    request: Request,
    db: Session = Depends(get_db),
):
    reset_row = db.scalar(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == _hash_token(payload.token))
    )
    if not reset_row or reset_row.is_used or _as_utc(reset_row.expires_at) < datetime.now(UTC):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired password reset token")

    user = db.get(User, reset_row.user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    reset_row.is_used = True
    user.hashed_password = hash_password(payload.new_password)
    db.execute(update(UserSession).where(UserSession.user_id == user.id).values(is_revoked=True))
    db.add_all([reset_row, user])
    record_audit_event(
        db,
        action="auth.password_reset_completed",
        resource_type="user",
        resource_id=user.id,
        user_id=user.id,
        request=request,
    )
    db.commit()
    return {"status": "password_updated", "sessions_revoked": True}


@router.get("/mfa/status")
def mfa_status(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    mfa = db.scalar(select(UserMFA).where(UserMFA.user_id == current_user.id))
    return {
        "is_enabled": bool(mfa and mfa.is_enabled),
        "backup_codes_remaining": len(mfa.backup_codes) if mfa else 0,
    }


@router.post("/mfa/setup")
def mfa_setup(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    secret = base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")
    backup_codes = [secrets.token_hex(4).upper() for _ in range(6)]
    mfa = db.scalar(select(UserMFA).where(UserMFA.user_id == current_user.id))
    if not mfa:
        mfa = UserMFA(user_id=current_user.id, secret=secret, is_enabled=False, backup_codes=backup_codes)
    else:
        mfa.secret = secret
        mfa.is_enabled = False
        mfa.backup_codes = backup_codes
        mfa.updated_at = datetime.now(UTC)
    db.add(mfa)
    db.commit()
    otpauth_uri = f"otpauth://totp/QuestArena:{current_user.email}?secret={secret}&issuer=QuestArena"
    return {"secret": secret, "otpauth_uri": otpauth_uri, "backup_codes": backup_codes}


@router.post("/mfa/enable")
def mfa_enable(
    payload: MFACodeBody,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mfa = db.scalar(select(UserMFA).where(UserMFA.user_id == current_user.id))
    if not mfa:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="MFA not initialized. Run setup first.")

    code = payload.code.strip().upper()
    valid = verify_totp_code(mfa.secret, code) or code in mfa.backup_codes
    if not valid:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid MFA verification code")

    mfa.is_enabled = True
    mfa.updated_at = datetime.now(UTC)
    db.add(mfa)
    record_audit_event(
        db,
        action="auth.mfa_enabled",
        resource_type="user",
        resource_id=current_user.id,
        user_id=current_user.id,
        request=request,
    )
    db.commit()
    return {"is_enabled": True}


@router.post("/mfa/disable")
def mfa_disable(
    payload: MFADisableBody,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.password, current_user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid password")
    mfa = db.scalar(select(UserMFA).where(UserMFA.user_id == current_user.id))
    if mfa:
        mfa.is_enabled = False
        mfa.updated_at = datetime.now(UTC)
        db.add(mfa)
    record_audit_event(
        db,
        action="auth.mfa_disabled",
        resource_type="user",
        resource_id=current_user.id,
        user_id=current_user.id,
        request=request,
    )
    db.commit()
    return {"is_enabled": False}


@router.get("/login-history")
def get_login_history(
    success_only: bool = Query(default=False),
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(LoginHistory).where(LoginHistory.user_id == current_user.id)
    if success_only:
        stmt = stmt.where(LoginHistory.status == "success")
    rows = db.scalars(stmt.order_by(desc(LoginHistory.created_at)).limit(limit)).all()
    return [
        {
            "id": r.id,
            "email": r.email,
            "ip_address": r.ip_address,
            "user_agent": r.user_agent,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/security-overview")
def get_security_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(UTC)
    mfa = db.scalar(select(UserMFA).where(UserMFA.user_id == current_user.id))
    active_sessions = (
        db.scalar(
            select(func.count(UserSession.id)).where(
                UserSession.user_id == current_user.id,
                UserSession.is_revoked.is_(False),
                UserSession.expires_at > now,
            )
        )
        or 0
    )
    recent_failed_logins = (
        db.scalar(
            select(func.count(LoginHistory.id)).where(
                LoginHistory.user_id == current_user.id,
                LoginHistory.status == "failed",
                LoginHistory.created_at >= now - timedelta(days=7),
            )
        )
        or 0
    )
    last_success = db.scalar(
        select(LoginHistory)
        .where(LoginHistory.user_id == current_user.id, LoginHistory.status == "success")
        .order_by(desc(LoginHistory.created_at))
        .limit(1)
    )
    return {
        "email_verified": bool(current_user.email_verified),
        "mfa_enabled": bool(mfa and mfa.is_enabled),
        "active_sessions_count": int(active_sessions),
        "recent_failed_logins": int(recent_failed_logins),
        "last_login_at": last_success.created_at.isoformat() if last_success else None,
    }
