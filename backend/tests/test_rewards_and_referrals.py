def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_daily_checkin_and_referral_redemption(client):
    h1 = _reg(client, "ref1@questarena.dev", "referrer1")
    h2 = _reg(client, "ref2@questarena.dev", "referee2")

    # Daily check-in idempotent
    c1 = client.post("/api/v1/rewards/daily-checkin", headers=h1)
    assert c1.status_code == 200
    assert c1.json()["already_checked_in"] is False
    c2 = client.post("/api/v1/rewards/daily-checkin", headers=h1)
    assert c2.json()["already_checked_in"] is True

    # Referral code generation & redemption
    code = client.get("/api/v1/rewards/referral-code", headers=h1).json()["referral_code"]
    assert client.post("/api/v1/rewards/redeem-referral", json={"referral_code": code}, headers=h1).status_code == 400

    red = client.post("/api/v1/rewards/redeem-referral", json={"referral_code": code}, headers=h2)
    assert red.status_code == 200
    assert red.json()["bonus_xp"] == 100

    assert client.get("/api/v1/auth/me", headers=h2).json()["xp"] == 100
