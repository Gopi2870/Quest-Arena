from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.season import Season, SeasonStanding
from app.models.user import User, UserRole


def test_seasons_active_and_my_history(client: TestClient, db_session: Session):
    assert client.get("/api/v1/seasons/my-history").status_code == 401

    user = User(
        email="sea_pr91@questarena.dev",
        username="sea_pr91",
        full_name="Season PR91",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    s_active = Season(name="Spring Blitz PR91", slug="spring-blitz-pr91", xp_multiplier=2.0, is_active=True)
    s_closed = Season(name="Winter Legacy PR91", slug="winter-legacy-pr91", xp_multiplier=1.0, is_active=False)
    db_session.add_all([s_active, s_closed])
    db_session.commit()
    db_session.refresh(s_active)
    db_session.refresh(s_closed)

    db_session.add(
        SeasonStanding(season_id=s_closed.id, user_id=user.id, season_xp=400, wins=3, rank_tier="Silver")
    )
    db_session.commit()

    headers = {"Authorization": f"Bearer {create_access_token(str(user.id), role=user.role.value)}"}
    assert (
        client.post(f"/api/v1/seasons/{s_active.id}/record-xp", json={"xp_earned": 150, "won": True}, headers=headers)
        .status_code
        == 200
    )

    active = client.get("/api/v1/seasons/active")
    assert active.status_code == 200
    assert [s["slug"] for s in active.json()] == ["spring-blitz-pr91"]

    hist = client.get("/api/v1/seasons/my-history", headers=headers)
    assert hist.status_code == 200
    by_id = {row["season_id"]: row for row in hist.json()}
    assert len(by_id) == 2
    assert by_id[s_active.id]["season_xp"] == 300
    assert by_id[s_active.id]["is_active"] is True
    assert by_id[s_closed.id]["season_xp"] == 400
    assert by_id[s_closed.id]["is_active"] is False
