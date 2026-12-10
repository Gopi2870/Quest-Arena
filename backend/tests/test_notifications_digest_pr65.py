from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.notification import Notification, NotificationCategory
from app.models.user import User, UserRole


def test_notification_digest_and_clear_read(client: TestClient, db_session: Session):
    assert client.get("/api/v1/notifications/digest").status_code == 401
    assert client.delete("/api/v1/notifications/clear-read").status_code == 401

    u1 = User(
        email="n1_pr65@questarena.dev",
        username="n1_pr65",
        full_name="Notif User 1",
        hashed_password="h",
        role=UserRole.USER,
    )
    u2 = User(
        email="n2_pr65@questarena.dev",
        username="n2_pr65",
        full_name="Notif User 2",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    db_session.add_all([
        Notification(
            user_id=u1.id,
            category=NotificationCategory.SYSTEM,
            title="Unread System",
            message="Pending action",
            is_read=False,
        ),
        Notification(
            user_id=u1.id,
            category=NotificationCategory.XP_EARNED,
            title="Read XP",
            message="+50 XP",
            is_read=True,
        ),
        Notification(
            user_id=u2.id,
            category=NotificationCategory.SYSTEM,
            title="Other User Read",
            message="Should stay",
            is_read=True,
        ),
    ])
    db_session.commit()

    h1 = {"Authorization": f"Bearer {create_access_token(str(u1.id), role=u1.role.value)}"}
    h2 = {"Authorization": f"Bearer {create_access_token(str(u2.id), role=u2.role.value)}"}

    digest = client.get("/api/v1/notifications/digest", headers=h1)
    assert digest.status_code == 200
    d = digest.json()
    assert d["total_count"] == 2
    assert d["unread_count"] == 1
    assert d["read_count"] == 1
    assert d["by_category_total"] == {"system": 1, "xp_earned": 1}
    assert len(d["latest_unread"]) == 1
    assert d["latest_unread"][0]["title"] == "Unread System"

    cleared = client.delete("/api/v1/notifications/clear-read", headers=h1)
    assert cleared.status_code == 200
    assert cleared.json() == {"status": "cleared", "deleted": 1}

    digest_after = client.get("/api/v1/notifications/digest", headers=h1).json()
    assert digest_after["total_count"] == 1
    assert digest_after["unread_count"] == 1
    assert digest_after["read_count"] == 0

    # Other user's read notification remains intact
    u2_digest = client.get("/api/v1/notifications/digest", headers=h2).json()
    assert u2_digest["total_count"] == 1
    assert u2_digest["read_count"] == 1
