from app.core.rate_limit import SlidingWindowRateLimiter
from app.core.security import create_access_token
from app.models.notification import NotificationCategory
from app.models.user import User, UserRole
from app.services.notification_service import create_notification


def test_notifications_preferences_and_read_workflow(client, db_session):
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "notif@questarena.dev", "username": "notif_u", "password": "Password123"},
    ).json()
    uid = reg["user"]["id"]
    h = {"Authorization": f"Bearer {reg['tokens']['access_token']}"}

    create_notification(
        db_session,
        user_id=uid,
        category=NotificationCategory.XP_EARNED,
        title="XP Awarded",
        message="You earned 150 XP!",
        link="/leaderboard",
    )
    db_session.commit()

    feed = client.get("/api/v1/notifications", headers=h)
    assert feed.status_code == 200
    assert feed.json()["unread_count"] == 1
    nid = feed.json()["items"][0]["id"]

    # Mark single read
    r1 = client.post(f"/api/v1/notifications/{nid}/read", headers=h)
    assert r1.status_code == 200
    assert r1.json()["is_read"] is True

    # Disable XP alerts in preferences -> new XP alert suppressed
    upd = client.put("/api/v1/notifications/preferences", json={"xp_alerts": False}, headers=h)
    assert upd.status_code == 200
    assert upd.json()["xp_alerts"] is False

    suppressed = create_notification(
        db_session,
        user_id=uid,
        category=NotificationCategory.XP_EARNED,
        title="Suppressed",
        message="Should not create",
    )
    assert suppressed is None


def test_audit_logs_admin_access_and_rate_limiter(client, db_session):
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "audit@questarena.dev", "username": "audit_u", "password": "Password123"},
    ).json()
    h = {"Authorization": f"Bearer {reg['tokens']['access_token']}"}

    # Regular user forbidden from audit logs
    assert client.get("/api/v1/audit-logs", headers=h).status_code == 403

    user = db_session.get(User, reg["user"]["id"])
    user.role = UserRole.ADMIN
    db_session.commit()
    admin_h = {"Authorization": f"Bearer {create_access_token(user.id, UserRole.ADMIN.value)}"}

    logs = client.get("/api/v1/audit-logs", headers=admin_h)
    assert logs.status_code == 200
    assert any(entry["action"] == "auth.register" for entry in logs.json())

    # Rate limiter unit check
    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
    assert limiter.check("ip1")[0] is True
    assert limiter.check("ip1")[0] is True
    assert limiter.check("ip1")[0] is False
