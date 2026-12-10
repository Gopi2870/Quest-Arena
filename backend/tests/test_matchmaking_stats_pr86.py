from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_matchmaking_stats_and_my_rating(client: TestClient, db_session: Session):
    assert client.get("/api/v1/matchmaking/rating/me").status_code == 401

    p1 = User(
        email="mm1_pr86@questarena.dev",
        username="mm1_pr86",
        full_name="MM One",
        hashed_password="h",
        role=UserRole.USER,
    )
    p2 = User(
        email="mm2_pr86@questarena.dev",
        username="mm2_pr86",
        full_name="MM Two",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([p1, p2])
    db_session.commit()
    db_session.refresh(p1)
    db_session.refresh(p2)

    h1 = {"Authorization": f"Bearer {create_access_token(str(p1.id), role=p1.role.value)}"}
    h2 = {"Authorization": f"Bearer {create_access_token(str(p2.id), role=p2.role.value)}"}

    assert client.post("/api/v1/matchmaking/queue", json={"category": "quiz"}, headers=h1).status_code == 200
    assert client.post("/api/v1/matchmaking/queue", json={"category": "coding"}, headers=h2).status_code == 200
    assert (
        client.post("/api/v1/matchmaking/duel-result", json={"opponent_id": p1.id, "won": True}, headers=h2).status_code
        == 200
    )

    stats = client.get("/api/v1/matchmaking/stats")
    assert stats.status_code == 200
    st = stats.json()
    assert st["queued_players"] == 2
    assert st["by_category_queued"] == {"quiz": 1, "coding": 1}
    assert st["total_rated_players"] == 2

    r2 = client.get("/api/v1/matchmaking/rating/me", headers=h2).json()
    assert r2["rank"] == 1
    assert r2["wins"] == 1
    assert r2["losses"] == 0
    assert r2["win_rate"] == 100.0
    assert r2["elo"] > 1200
