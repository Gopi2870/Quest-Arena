from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_study_rooms_search_my_and_summary(client: TestClient, db_session: Session):
    assert client.get("/api/v1/study-rooms/my").status_code == 401
    assert client.get("/api/v1/study-rooms/1/summary").status_code == 401

    host = User(
        email="sr_host_pr73@questarena.dev",
        username="sr_host_pr73",
        full_name="Host PR73",
        hashed_password="h",
        role=UserRole.USER,
    )
    outsider = User(
        email="sr_out_pr73@questarena.dev",
        username="sr_out_pr73",
        full_name="Outsider PR73",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([host, outsider])
    db_session.commit()
    db_session.refresh(host)
    db_session.refresh(outsider)

    h_host = {"Authorization": f"Bearer {create_access_token(str(host.id), role=host.role.value)}"}
    h_out = {"Authorization": f"Bearer {create_access_token(str(outsider.id), role=outsider.role.value)}"}

    r1 = client.post(
        "/api/v1/study-rooms",
        json={"title": "Graphs Prep", "topic": "Algorithms", "max_participants": 10},
        headers=h_host,
    ).json()
    r2 = client.post(
        "/api/v1/study-rooms",
        json={"title": "SQL Tuning", "topic": "Databases", "max_participants": 8},
        headers=h_host,
    ).json()

    by_topic = client.get("/api/v1/study-rooms?topic=Algorithms").json()
    assert len(by_topic) == 1
    assert by_topic[0]["id"] == r1["id"]

    by_q = client.get("/api/v1/study-rooms?q=SQL").json()
    assert len(by_q) == 1
    assert by_q[0]["id"] == r2["id"]

    client.post(
        f"/api/v1/study-rooms/{r1['id']}/notes",
        json={"title": "BFS Notes", "content": "Use a queue for shortest path."},
        headers=h_host,
    )
    t1 = client.post(f"/api/v1/study-rooms/{r1['id']}/tasks", json={"title": "Solve 2Sum"}, headers=h_host).json()
    client.post(f"/api/v1/study-rooms/{r1['id']}/tasks", json={"title": "Solve Dijkstra"}, headers=h_host)
    client.post(f"/api/v1/study-rooms/{r1['id']}/tasks/{t1['id']}/toggle", headers=h_host)

    assert client.get(f"/api/v1/study-rooms/{r1['id']}/summary", headers=h_out).status_code == 403

    summary = client.get(f"/api/v1/study-rooms/{r1['id']}/summary", headers=h_host)
    assert summary.status_code == 200
    s = summary.json()
    assert s["participants_count"] == 1
    assert s["notes_count"] == 1
    assert s["tasks_total"] == 2
    assert s["tasks_completed"] == 1

    my_rooms = client.get("/api/v1/study-rooms/my", headers=h_host)
    assert my_rooms.status_code == 200
    assert len(my_rooms.json()) == 2
