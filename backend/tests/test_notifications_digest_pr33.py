from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.notification import NotificationCategory
from app.models.user import User, UserRole
from app.services.notification_service import create_notification


def test_notification_unread_summary_category_read_and_owner_delete(client, db_session: Session):
    u1 = User(
        email="notif_u1_pr33@questarena.dev",
        username="notif_u1_pr33",
        full_name="U1",
        hashed_password="h",
        role=UserRole.USER,
    )
    u2 = User(
        email="notif_u2_pr33@questarena.dev",
        username="notif_u2_pr33",
        full_name="U2",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    n1 = create_notification(
        db_session,
        user_id=u1.id,
        title="XP Earned",
        message="+100 XP",
        category=NotificationCategory.XP_EARNED,
    )
    create_notification(
        db_session,
        user_id=u1.id,
        title="Match Ready",
        message="Round 1",
        category=NotificationCategory.TOURNAMENT_UPDATE,
    )
    db_session.commit()
    db_session.refresh(n1)

    h1 = {"Authorization": f"Bearer {create_access_token(u1.id, u1.role.value)}"}
    h2 = {"Authorization": f"Bearer {create_access_token(u2.id, u2.role.value)}"}

    summary = client.get("/api/v1/notifications/unread-summary", headers=h1)
    assert summary.status_code == 200
    assert summary.json()["total_unread"] == 2
    assert summary.json()["by_category"][NotificationCategory.XP_EARNED.value] == 1

    # Filter by category
    filtered = client.get(
        f"/api/v1/notifications?category={NotificationCategory.TOURNAMENT_UPDATE.value}",
        headers=h1,
    )
    assert filtered.status_code == 200
    assert len(filtered.json()["items"]) == 1

    # Mark XP_EARNED category read -> 1 unread remaining
    rc = client.post(
        f"/api/v1/notifications/read-category/{NotificationCategory.XP_EARNED.value}",
        headers=h1,
    )
    assert rc.status_code == 200
    assert rc.json()["updated"] == 1

    # Other user cannot delete u1's notification (404); owner can delete (204)
    assert client.delete(f"/api/v1/notifications/{n1.id}", headers=h2).status_code == 404
    assert client.delete(f"/api/v1/notifications/{n1.id}", headers=h1).status_code == 204
