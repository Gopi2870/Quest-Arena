from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.tournament import Team, TeamMember
from app.models.user import User, UserRole


def test_team_directory_my_requests_and_withdraw(client: TestClient, db_session: Session):
    assert client.get("/api/v1/teams/my-requests").status_code == 401
    assert client.delete("/api/v1/teams/1/join-requests/my").status_code == 401

    cap = User(
        email="cap_pr62@questarena.dev",
        username="cap_pr62",
        full_name="Captain PR62",
        hashed_password="h",
        role=UserRole.USER,
    )
    applicant = User(
        email="app_pr62@questarena.dev",
        username="app_pr62",
        full_name="Applicant PR62",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([cap, applicant])
    db_session.commit()
    db_session.refresh(cap)
    db_session.refresh(applicant)

    t1 = Team(name="Quantum Falcons", invite_code="QF62", captain_id=cap.id)
    t2 = Team(name="Binary Wolves", invite_code="BW62", captain_id=cap.id)
    db_session.add_all([t1, t2])
    db_session.commit()
    db_session.refresh(t1)
    db_session.refresh(t2)
    db_session.add(TeamMember(team_id=t1.id, user_id=cap.id))
    db_session.commit()

    directory = client.get("/api/v1/teams/directory?q=Falcons")
    assert directory.status_code == 200
    items = directory.json()
    assert len(items) == 1
    assert items[0]["name"] == "Quantum Falcons"
    assert items[0]["member_count"] == 1

    h_app = {"Authorization": f"Bearer {create_access_token(str(applicant.id), role=applicant.role.value)}"}
    join_resp = client.post(
        f"/api/v1/teams/{t1.id}/join-requests",
        json={"message": "Ready to compete!"},
        headers=h_app,
    )
    assert join_resp.status_code == 201

    my_reqs = client.get("/api/v1/teams/my-requests", headers=h_app)
    assert my_reqs.status_code == 200
    assert len(my_reqs.json()) == 1
    assert my_reqs.json()[0]["team_name"] == "Quantum Falcons"
    assert my_reqs.json()[0]["status"] == "pending"

    withdraw = client.delete(f"/api/v1/teams/{t1.id}/join-requests/my", headers=h_app)
    assert withdraw.status_code == 200
    assert withdraw.json()["status"] == "withdrawn"

    assert client.get("/api/v1/teams/my-requests", headers=h_app).json() == []
    assert client.delete(f"/api/v1/teams/{t1.id}/join-requests/my", headers=h_app).status_code == 404
