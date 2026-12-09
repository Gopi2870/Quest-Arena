from app.models.user import User


def test_reward_catalog_idempotent_redemption_and_rules(client, db_session):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "rewards_v8@questarena.dev",
            "username": "rewardsv8",
            "password": "Password123!",
            "full_name": "Rewards V8",
        },
    )
    assert reg.status_code == 201
    user_id = reg.json()["user"]["id"]
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    catalog = client.get("/api/v1/gamification/rewards/catalog")
    assert catalog.status_code == 200
    items = catalog.json()
    assert len(items) >= 4
    cheapest = items[0]

    # Insufficient XP rejected
    fail_res = client.post(
        f"/api/v1/gamification/rewards/{cheapest['id']}/redeem",
        json={"idempotency_key": "idem-fail-1"},
        headers=headers,
    )
    assert fail_res.status_code == 400

    # Credit 300 XP and redeem with idempotency key
    user = db_session.get(User, user_id)
    user.xp = 300
    db_session.add(user)
    db_session.commit()

    ok_res = client.post(
        f"/api/v1/gamification/rewards/{cheapest['id']}/redeem",
        json={"idempotency_key": "idem-ok-1"},
        headers=headers,
    )
    assert ok_res.status_code == 201
    assert ok_res.json()["idempotent_replay"] is False
    expected_remaining = 300 - cheapest["xp_cost"]
    assert ok_res.json()["remaining_xp"] == expected_remaining

    # Replay same idempotency_key must NOT double-spend XP
    replay = client.post(
        f"/api/v1/gamification/rewards/{cheapest['id']}/redeem",
        json={"idempotency_key": "idem-ok-1"},
        headers=headers,
    )
    assert replay.status_code == 201
    assert replay.json()["idempotent_replay"] is True
    assert replay.json()["remaining_xp"] == expected_remaining

    history = client.get("/api/v1/gamification/rewards/history", headers=headers)
    assert history.status_code == 200
    assert len(history.json()) == 1

    rules = client.get("/api/v1/gamification/rules")
    assert rules.status_code == 200
    assert any(r["rule_key"] == "daily_checkin" for r in rules.json())
