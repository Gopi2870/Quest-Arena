from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.core.security_audit import (
    scan_text_for_secrets,
    validate_safe_external_url,
    validate_upload_metadata,
)
from app.models.user import User, UserRole


def test_upload_ssrf_and_secret_scanners():
    assert validate_upload_metadata("mockup.png", "image/png", 1024)[0] is True
    assert validate_upload_metadata("../etc/passwd", "image/png", 1024)[0] is False
    assert validate_upload_metadata("xss.svg", "image/svg+xml", 1024)[0] is False
    assert validate_upload_metadata("huge.pdf", "application/pdf", 25 * 1024 * 1024)[0] is False

    assert validate_safe_external_url("https://hooks.example.com/quest")[0] is True
    assert validate_safe_external_url("http://169.254.169.254/latest/meta-data")[0] is False
    assert validate_safe_external_url("javascript:alert(1)")[0] is False
    assert validate_safe_external_url("http://127.0.0.1:8000/admin")[0] is False

    assert scan_text_for_secrets("ghp_1234567890abcdefghij123456") is True
    assert scan_text_for_secrets("normal user bio text") is False


def test_security_v26_endpoints_and_posture_rbac(client, db_session: Session):
    user = User(
        email="sec_user@questarena.dev",
        username="sec_user",
        full_name="Sec User",
        hashed_password="h",
        role=UserRole.USER,
    )
    admin = User(
        email="sec_admin@questarena.dev",
        username="sec_admin",
        full_name="Sec Admin",
        hashed_password="h",
        role=UserRole.ADMIN,
    )
    db_session.add_all([user, admin])
    db_session.commit()
    db_session.refresh(user)
    db_session.refresh(admin)

    user_token = create_access_token(user.id, user.role.value)
    admin_token = create_access_token(admin.id, admin.role.value)

    bad_upload = client.post(
        "/api/v1/security/v2/validate-upload",
        json={"filename": "../secret.png", "mime_type": "image/png", "size_bytes": 512},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert bad_upload.status_code == 400

    bad_url = client.post(
        "/api/v1/security/v2/validate-webhook-url",
        json={"url": "http://169.254.169.254/latest"},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert bad_url.status_code == 400

    assert (
        client.get("/api/v1/security/v2/posture", headers={"Authorization": f"Bearer {user_token}"}).status_code
        == 403
    )
    posture = client.get("/api/v1/security/v2/posture", headers={"Authorization": f"Bearer {admin_token}"})
    assert posture.status_code == 200
    assert posture.json()["cors_wildcard_disabled"] is True
    assert posture.json()["ssrf_guard_enabled"] is True
