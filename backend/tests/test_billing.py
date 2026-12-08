def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_subscription_checkout_invoices_and_cancel(client):
    h = _reg(client, "pro@questarena.dev", "prouser")

    plans = client.get("/api/v1/billing/plans").json()
    assert len(plans) == 3

    sub = client.get("/api/v1/billing/subscription", headers=h).json()
    assert sub["tier"] == "free"
    assert sub["monthly_ai_quota"] == 20

    # Upgrade to Pro
    upgraded = client.post("/api/v1/billing/checkout", json={"tier": "pro"}, headers=h)
    assert upgraded.status_code == 200
    assert upgraded.json()["tier"] == "pro"
    assert upgraded.json()["monthly_ai_quota"] == 250

    invoices = client.get("/api/v1/billing/invoices", headers=h).json()
    assert len(invoices) == 1
    assert invoices[0]["amount_cents"] == 1900
    assert invoices[0]["status"] == "paid"

    # Cancel
    canceled = client.post("/api/v1/billing/cancel", headers=h)
    assert canceled.status_code == 200
    assert canceled.json()["tier"] == "free"
    assert canceled.json()["status"] == "canceled"
