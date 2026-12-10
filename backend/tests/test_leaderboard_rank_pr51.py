from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_leaderboard_personal_rank_and_summary(client, db_session: Session):
    u1 = User(
        email="lb_u1_pr51@questarena.dev",
        username="lb_u1_pr51",
        full_name="Leader",
        hashed_password="h",
        role=UserRole.USER,
        xp=500,
    )
    u2 = User(
        email="lb_u2_pr51@questarena.dev",
        username="lb_u2_pr51",
        full_name="Runner",
        hashed_password="h",
        role=UserRole.USER,
        xp=300,
    )
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    h1 = {"Authorization": f"Bearer {create_access_token(u1.id, u1.role.value)}"}
    h2 = {"Authorization": f"Bearer {create_access_token(u2.id, u2.role.value)}"}

    r1 = client.get("/api/v1/gamification/leaderboard/me", headers=h1)
    assert r1.status_code == 200
    assert r1.json()["rank"] == 1
    assert r1.json()["xp_to_next_rank"] == 0

    r2 = client.get("/api/v1/gamification/leaderboard/me", headers=h2)
    assert r2.status_code == 200
    assert r2.json()["rank"] == 2
    assert r2.json()["xp_to_next_rank"] == 200

    summary = client.get("/api/v1/gamification/leaderboard/summary")
    assert summary.status_code == 200
    assert summary.json()["total_active_users"] == 2
    assert summary.json()["top_xp"] == 500
    assert summary.json()["average_xp"] == 400.0
