from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_mentorship_stats_and_my_summary(client: TestClient, db_session: Session):
    assert client.get("/api/v1/mentorship/my-summary").status_code == 401

    mentor = User(
        email="m_pr74@questarena.dev",
        username="m_pr74",
        full_name="Mentor PR74",
        hashed_password="h",
        role=UserRole.USER,
    )
    mentee = User(
        email="me_pr74@questarena.dev",
        username="me_pr74",
        full_name="Mentee PR74",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([mentor, mentee])
    db_session.commit()
    db_session.refresh(mentor)
    db_session.refresh(mentee)

    h_mentor = {"Authorization": f"Bearer {create_access_token(str(mentor.id), role=mentor.role.value)}"}
    h_mentee = {"Authorization": f"Bearer {create_access_token(str(mentee.id), role=mentee.role.value)}"}

    assert (
        client.post(
            "/api/v1/mentorship/become-mentor",
            json={"headline": "Algorithms & System Design Mentor", "specialties": ["coding"]},
            headers=h_mentor,
        ).status_code
        == 201
    )

    sess = client.post(
        "/api/v1/mentorship/sessions",
        json={"mentor_user_id": mentor.id, "topic": "Dynamic Programming", "notes": "Need DP help"},
        headers=h_mentee,
    )
    assert sess.status_code == 201
    sess_id = sess.json()["id"]

    assert client.post(f"/api/v1/mentorship/sessions/{sess_id}/accept", headers=h_mentor).status_code == 200
    assert client.post(f"/api/v1/mentorship/sessions/{sess_id}/complete", headers=h_mentor).status_code == 200

    stats = client.get("/api/v1/mentorship/stats").json()
    assert stats == {
        "total_mentors": 1,
        "available_mentors": 1,
        "total_sessions": 1,
        "completed_sessions": 1,
        "pending_sessions": 0,
    }

    m_summary = client.get("/api/v1/mentorship/my-summary", headers=h_mentor).json()
    assert m_summary["is_mentor"] is True
    assert m_summary["is_available"] is True
    assert m_summary["sessions_as_mentor"] == 1
    assert m_summary["completed_sessions"] == 1
    assert m_summary["xp_earned_as_mentor"] > 0

    me_summary = client.get("/api/v1/mentorship/my-summary", headers=h_mentee).json()
    assert me_summary["is_mentor"] is False
    assert me_summary["sessions_as_mentee"] == 1
    assert me_summary["completed_sessions"] == 1
