from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.core.security import get_current_user, require_roles
from app.core.security_audit import validate_safe_external_url, validate_upload_metadata
from app.models.user import User, UserRole

router = APIRouter(prefix="/security/v2", tags=["Security & Abuse Prevention"])


class UploadValidateRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    mime_type: str = Field(min_length=3, max_length=100)
    size_bytes: int = Field(ge=0)


class UrlValidateRequest(BaseModel):
    url: str = Field(min_length=4, max_length=1000)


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
