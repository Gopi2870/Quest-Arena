from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.gamification import XPTransaction
from app.models.user import User, UserRole


def test_quests_v37_progression_idempotent_claim_and_velocity_guard(client, db_session: Session):
    admin = User(
        email="quest_admin_37@questarena.dev",
        username="quest_admin_37",
        full_name="Quest Admin",
        hashed_password="h",
        role=UserRole.ADMIN,
    )
    player = User(
        email="quest_player_37@questarena.dev",
        username="quest_player_37",
        full_name="Quest Player",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([admin, player])
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(player)

    admin_token = create_access_token(admin.id, admin.role.value)
    player_token = create_access_token(player.id, player.role.value)

    q = client.post(
        "/api/v1/gamification/v2/quests",
        json={
            "code": "weekly_coder_37",
            "title": "Solve 2 Coding Quests",
            "cadence": "weekly",
            "target_count": 2,
            "xp_reward": 250,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert q.status_code == 201
    qid = q.json()["id"]

    # Advance 1/2 -> not claimable yet
    p1 = client.post(
        f"/api/v1/gamification/v2/quests/{qid}/progress",
        json={"increment": 1},
        headers={"Authorization": f"Bearer {player_token}"},
    )
    assert p1.status_code == 200
    assert p1.json()["completed"] is False

    early_claim = client.post(
        f"/api/v1/gamification/v2/quests/{qid}/claim",
        headers={"Authorization": f"Bearer {player_token}"},
    )
    assert early_claim.status_code == 422

    # Advance 2/2 -> completed -> claim succeeds once, duplicate returns 409
    p2 = client.post(
        f"/api/v1/gamification/v2/quests/{qid}/progress",
        json={"increment": 1},
        headers={"Authorization": f"Bearer {player_token}"},
    )
    assert p2.json()["completed"] is True

    claim1 = client.post(
        f"/api/v1/gamification/v2/quests/{qid}/claim",
        headers={"Authorization": f"Bearer {player_token}"},
    )
    assert claim1.status_code == 200
    assert claim1.json()["xp_awarded"] == 250

    claim2 = client.post(
        f"/api/v1/gamification/v2/quests/{qid}/claim",
        headers={"Authorization": f"Bearer {player_token}"},
    )
    assert claim2.status_code == 409

    # Velocity guard: seed 1900 XP within 1 hour, then try claiming a 200 XP quest -> 403
    db_session.add(
        XPTransaction(
            user_id=player.id,
            amount=1900,
            reason="seed_velocity_test",
            reference_key="vel-37-seed",
        )
    )
    db_session.commit()

    q2 = client.post(
        "/api/v1/gamification/v2/quests",
        json={"code": "daily_fast_37", "title": "Daily Sprint", "cadence": "daily", "target_count": 1, "xp_reward": 200},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    qid2 = q2.json()["id"]
    client.post(
        f"/api/v1/gamification/v2/quests/{qid2}/progress",
        json={"increment": 1},
        headers={"Authorization": f"Bearer {player_token}"},
    )
    blocked = client.post(
        f"/api/v1/gamification/v2/quests/{qid2}/claim",
        headers={"Authorization": f"Bearer {player_token}"},
    )
    assert blocked.status_code == 403

    analytics = client.get(
        "/api/v1/gamification/v2/rewards/analytics",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert analytics.status_code == 200
    assert analytics.json()["total_claims"] >= 1
