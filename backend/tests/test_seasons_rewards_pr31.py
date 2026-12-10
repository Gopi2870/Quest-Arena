from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_season_standings_close_and_idempotent_reward_claim(client, db_session: Session):
    admin = User(
        email="s_admin_pr31@questarena.dev",
        username="s_admin_pr31",
        full_name="Season Admin",
        hashed_password="h",
        role=UserRole.ADMIN,
    )
    player = User(
        email="s_player_pr31@questarena.dev",
        username="s_player_pr31",
        full_name="Season Player",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([admin, player])
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(player)

    h_admin = {"Authorization": f"Bearer {create_access_token(admin.id, admin.role.value)}"}
    h_player = {"Authorization": f"Bearer {create_access_token(player.id, player.role.value)}"}

    season = client.post(
        "/api/v1/seasons",
        json={"name": "PR31 Winter Split", "xp_multiplier": 2.0},
        headers=h_admin,
    )
    assert season.status_code == 201
    sid = season.json()["id"]

    # Record XP -> 100 * 2.0 = 200
    rec = client.post(
        f"/api/v1/seasons/{sid}/record-xp",
        json={"xp_earned": 100, "won": True},
        headers=h_player,
    )
    assert rec.status_code == 200

    my_st = client.get(f"/api/v1/seasons/{sid}/standings/my", headers=h_player)
    assert my_st.status_code == 200
    assert my_st.json()["season_xp"] == 200
    assert my_st.json()["rank"] == 1

    # Cannot claim while active
    assert client.post(f"/api/v1/seasons/{sid}/claim-reward", headers=h_player).status_code == 400

    # Non-admin cannot close season (403); admin closes
    assert client.post(f"/api/v1/seasons/{sid}/close", headers=h_player).status_code == 403
    closed = client.post(f"/api/v1/seasons/{sid}/close", headers=h_admin)
    assert closed.status_code == 200
    assert closed.json()["is_active"] is False

    # Claim reward idempotently
    c1 = client.post(f"/api/v1/seasons/{sid}/claim-reward", headers=h_player)
    assert c1.status_code == 200
    assert c1.json()["awarded"] is True
    xp_after_first = c1.json()["total_xp"]

    c2 = client.post(f"/api/v1/seasons/{sid}/claim-reward", headers=h_player)
    assert c2.status_code == 200
    assert c2.json()["awarded"] is False
    assert c2.json()["total_xp"] == xp_after_first
