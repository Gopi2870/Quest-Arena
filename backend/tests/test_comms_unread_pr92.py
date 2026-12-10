from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_comms_unread_count_and_mark_conversation_read(client: TestClient, db_session: Session):
    assert client.get("/api/v1/communications/messages/unread-count").status_code == 401

    u1 = User(
        email="cm1_pr92@questarena.dev",
        username="cm1_pr92",
        full_name="Comms One",
        hashed_password="h",
        role=UserRole.USER,
    )
    u2 = User(
        email="cm2_pr92@questarena.dev",
        username="cm2_pr92",
        full_name="Comms Two",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    h1 = {"Authorization": f"Bearer {create_access_token(str(u1.id), role=u1.role.value)}"}
    h2 = {"Authorization": f"Bearer {create_access_token(str(u2.id), role=u2.role.value)}"}

    for i in range(2):
        res = client.post(
            "/api/v1/communications/messages",
            json={"recipient_username": u2.username, "subject": f"Hi {i}", "body": f"Message body {i}"},
            headers=h1,
        )
        assert res.status_code == 201

    assert client.get("/api/v1/communications/messages/unread-count", headers=h2).json() == {"unread_messages": 2}
    assert client.post("/api/v1/communications/conversations/nonexistent/read", headers=h2).status_code == 404

    read_resp = client.post(f"/api/v1/communications/conversations/{u1.username}/read", headers=h2)
    assert read_resp.status_code == 200
    assert read_resp.json() == {"status": "ok", "updated": 2}

    assert client.get("/api/v1/communications/messages/unread-count", headers=h2).json() == {"unread_messages": 0}
