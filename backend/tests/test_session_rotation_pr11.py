from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.models.auth_ext import UserSession


def test_refresh_token_rotation_reuse_detection_and_session_cleanup(client, db_session: Session):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "rot_pr11@questarena.dev",
            "username": "rot_pr11",
            "full_name": "Rotation User",
            "password": "Password123!",
        },
    )
    assert reg.status_code == 201
    user_id = reg.json()["user"]["id"]
    access1 = reg.json()["tokens"]["access_token"]
    refresh1 = reg.json()["tokens"]["refresh_token"]

    # Rotate refresh1 -> receives refresh2
    rot = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh1})
    assert rot.status_code == 200
    refresh2 = rot.json()["refresh_token"]
    assert refresh2 != refresh1

    # Reusing refresh1 triggers reuse detection (401), revokes all sessions, and logs audit event
    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh1})
    assert reuse.status_code == 401
    assert "reuse" in reuse.json()["detail"].lower()

    sessions = db_session.scalars(select(UserSession).where(UserSession.user_id == user_id)).all()
    assert len(sessions) >= 1
    assert all(s.is_revoked for s in sessions)

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.user_id == user_id,
            AuditLog.action == "auth.refresh_token_reuse_detected",
        )
    )
    assert audit is not None

    # Expired session cleanup
    db_session.add(
        UserSession(
            user_id=user_id,
            token_jti="expired-jti-pr11",
            expires_at=datetime.now(UTC) - timedelta(days=2),
        )
    )
    db_session.commit()

    clean = client.post(
        "/api/v1/users/me/sessions/cleanup-expired",
        headers={"Authorization": f"Bearer {access1}"},
    )
    assert clean.status_code == 200
    assert clean.json()["deleted"] == 1
