from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.gamification import XPTransaction
from app.models.rewards_v2 import RewardCatalogItem
from app.models.user import User, UserRole


def test_reward_eligibility_stock_depletion_and_ledger_verification(client, db_session: Session):
    user = User(
        email="gam_pr17@questarena.dev",
        username="gam_pr17",
        full_name="Gamification PR17",
        hashed_password="h",
        role=UserRole.USER,
        xp=300,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    db_session.add(
        XPTransaction(user_id=user.id, amount=300, reason="initial_seed", reference_key="pr17-seed-1")
    )
    limited_item = RewardCatalogItem(
        code="limited_hoodie_pr17",
        title="Limited Hoodie",
        description="Only 1 in stock",
        xp_cost=200,
        category="merch",
        stock_remaining=1,
        is_active=True,
    )
    db_session.add(limited_item)
    db_session.commit()
    db_session.refresh(limited_item)

    token = create_access_token(user.id, user.role.value)

    elig = client.get("/api/v1/gamification/rewards/eligibility", headers={"Authorization": f"Bearer {token}"})
    assert elig.status_code == 200
    hoodie = next(i for i in elig.json()["items"] if i["code"] == "limited_hoodie_pr17")
    assert hoodie["eligible"] is True
    assert hoodie["xp_shortfall"] == 0

    # Redeem 1st -> succeeds, stock drops to 0
    r1 = client.post(
        f"/api/v1/gamification/rewards/{limited_item.id}/redeem",
        json={"idempotency_key": "pr17-redeem-1"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r1.status_code == 201
    assert r1.json()["remaining_xp"] == 100

    # Idempotent replay returns same result without charging again
    r_replay = client.post(
        f"/api/v1/gamification/rewards/{limited_item.id}/redeem",
        json={"idempotency_key": "pr17-redeem-1"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r_replay.status_code == 201
    assert r_replay.json()["idempotent_replay"] is True

    # New key hits stock depletion -> 409 Conflict
    r2 = client.post(
        f"/api/v1/gamification/rewards/{limited_item.id}/redeem",
        json={"idempotency_key": "pr17-redeem-2"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r2.status_code == 409

    # Ledger verification confirms 300 minted - 200 spent = 100 balanced
    verify = client.get("/api/v1/gamification/ledger/verify", headers={"Authorization": f"Bearer {token}"})
    assert verify.status_code == 200
    v = verify.json()
    assert v["balanced"] is True
    assert v["total_minted"] == 300
    assert v["total_spent"] == 200
    assert v["profile_xp"] == 100
