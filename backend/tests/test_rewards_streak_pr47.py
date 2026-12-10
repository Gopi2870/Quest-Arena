def _reg(client, email: str, username: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_checkin_history_referral_leaderboard_and_double_redeem_guard(client):
    h_ref1 = _reg(client, "ref1_pr47@questarena.dev", "ref1_pr47")
    h_ref2 = _reg(client, "ref2_pr47@questarena.dev", "ref2_pr47")
    h_new = _reg(client, "new_pr47@questarena.dev", "new_pr47")

    # Daily check-in + history
    assert client.post("/api/v1/rewards/daily-checkin", headers=h_new).status_code == 200
    hist = client.get("/api/v1/rewards/checkins/history", headers=h_new)
    assert hist.status_code == 200
    assert len(hist.json()) == 1

    # Referral codes
    c1 = client.get("/api/v1/rewards/referral-code", headers=h_ref1).json()["referral_code"]
    c2 = client.get("/api/v1/rewards/referral-code", headers=h_ref2).json()["referral_code"]

    # Redeem c1 succeeds; redeeming c2 by same user blocked (409)
    assert client.post("/api/v1/rewards/redeem-referral", json={"referral_code": c1}, headers=h_new).status_code == 200
    assert client.post("/api/v1/rewards/redeem-referral", json={"referral_code": c2}, headers=h_new).status_code == 409

    lb = client.get("/api/v1/rewards/referrals/leaderboard")
    assert lb.status_code == 200
    assert any(r["username"] == "ref1_pr47" and r["redeemed_count"] == 1 for r in lb.json())
