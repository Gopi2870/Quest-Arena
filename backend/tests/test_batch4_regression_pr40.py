from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.notification import NotificationCategory
from app.models.user import User, UserRole
from app.services.notification_service import create_notification


def test_batch4_cross_subsystem_regression(client, db_session: Session):
    admin = User(
        email="b4_adm@questarena.dev",
        username="b4_adm",
        full_name="B4 Admin",
        hashed_password="h",
        role=UserRole.ADMIN,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    h_adm = {"Authorization": f"Bearer {create_access_token(admin.id, admin.role.value)}"}

    r1 = client.post(
        "/api/v1/auth/register",
        json={"email": "b4_u1@questarena.dev", "username": "b4_u1", "password": "Password123"},
    )
    r2 = client.post(
        "/api/v1/auth/register",
        json={"email": "b4_u2@questarena.dev", "username": "b4_u2", "password": "Password123"},
    )
    assert r1.status_code == 201 and r2.status_code == 201
    h1 = {"Authorization": f"Bearer {r1.json()['tokens']['access_token']}"}
    u1_id = r1.json()["user"]["id"]

    # 1. Season standings & reward claim
    s = client.post("/api/v1/seasons", json={"name": "Batch4 Split", "xp_multiplier": 1.5}, headers=h_adm)
    assert s.status_code == 201
    sid = s.json()["id"]
    assert client.post(f"/api/v1/seasons/{sid}/record-xp", json={"xp_earned": 100, "won": True}, headers=h1).status_code == 200
    assert client.post(f"/api/v1/seasons/{sid}/close", headers=h_adm).status_code == 200
    assert client.post(f"/api/v1/seasons/{sid}/claim-reward", headers=h1).json()["awarded"] is True

    # 2. Notification unread summary
    create_notification(
        db_session,
        user_id=u1_id,
        title="B4 Alert",
        message="Welcome",
        category=NotificationCategory.SYSTEM,
    )
    db_session.commit()
    assert client.get("/api/v1/notifications/unread-summary", headers=h1).json()["total_unread"] >= 1

    # 3. Direct message thread
    assert (
        client.post(
            "/api/v1/communications/messages",
            json={"recipient_username": "b4_u2", "subject": "Hi", "body": "Ready?"},
            headers=h1,
        ).status_code
        == 201
    )
    assert len(client.get("/api/v1/communications/conversations/b4_u2", headers=h1).json()) == 1

    # 4. Team invite rotation
    tm = client.post("/api/v1/teams", json={"name": "B4 Squad"}, headers=h1)
    assert tm.status_code == 201
    assert client.post(f"/api/v1/teams/{tm.json()['id']}/regenerate-invite", headers=h1).status_code == 200

    # 5. Promo code validation
    assert (
        client.post(
            "/api/v1/billing/promo-codes",
            json={"code": "B4PROMO", "discount_percent": 25, "max_uses": 5},
            headers=h_adm,
        ).status_code
        == 201
    )
    assert (
        client.post("/api/v1/billing/promo-codes/validate", json={"code": "B4PROMO", "tier": "pro"}, headers=h1)
        .json()["valid"]
        is True
    )

    # 6. Feature flag check & user security activity
    assert (
        client.put("/api/v1/admin/feature-flags/b4_flag", json={"enabled": True}, headers=h_adm).status_code == 200
    )
    assert client.get("/api/v1/admin/feature-flags/b4_flag/check").json()["enabled"] is True
    assert client.get("/api/v1/users/me/security-activity", headers=h1).status_code == 200
