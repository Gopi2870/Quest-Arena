def test_entitlements_premium_analytics_and_paid_event_idempotency(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "billing_v14@questarena.dev",
            "username": "billingv14",
            "password": "Password123!",
            "full_name": "Billing V14",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    # Free tier blocked from premium analytics and hosting paid events
    ent_free = client.get("/api/v1/billing/entitlements/my", headers=headers)
    assert ent_free.status_code == 200
    assert ent_free.json()["can_host_paid_events"] is False
    assert client.get("/api/v1/billing/premium-analytics", headers=headers).status_code == 403
    assert (
        client.post(
            "/api/v1/billing/paid-events",
            json={"title": "Pro Cup", "ticket_price_cents": 1500, "capacity": 50},
            headers=headers,
        ).status_code
        == 403
    )

    # Upgrade to Pro
    up = client.post("/api/v1/billing/checkout", json={"tier": "pro"}, headers=headers)
    assert up.status_code == 200

    ent_pro = client.get("/api/v1/billing/entitlements/my", headers=headers)
    assert ent_pro.status_code == 200
    assert ent_pro.json()["can_host_paid_events"] is True

    prem = client.get("/api/v1/billing/premium-analytics", headers=headers)
    assert prem.status_code == 200
    assert prem.json()["tier"] == "pro"

    ev = client.post(
        "/api/v1/billing/paid-events",
        json={"title": "QuestArena Pro Invitational", "ticket_price_cents": 2500, "capacity": 10},
        headers=headers,
    )
    assert ev.status_code == 201
    ev_id = ev.json()["id"]

    # Idempotent ticket purchase
    t1 = client.post(
        f"/api/v1/billing/paid-events/{ev_id}/purchase",
        json={"idempotency_key": "tkt-v14-1"},
        headers=headers,
    )
    assert t1.status_code == 201
    assert t1.json()["idempotent_replay"] is False

    t2 = client.post(
        f"/api/v1/billing/paid-events/{ev_id}/purchase",
        json={"idempotency_key": "tkt-v14-1"},
        headers=headers,
    )
    assert t2.status_code == 201
    assert t2.json()["idempotent_replay"] is True

    events = client.get("/api/v1/billing/paid-events")
    assert events.status_code == 200
    assert events.json()[0]["tickets_sold"] == 1
