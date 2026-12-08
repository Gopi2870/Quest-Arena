def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "StrongPassword123"},
    )
    assert res.status_code == 201
    return res.json()["user"]["id"], {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_full_platform_end_to_end_lifecycle(client):
    # 1. Users & Subscriptions
    _, owner_h = _reg(client, "e2e_owner@questarena.dev", "e2e_owner")
    _, player_h = _reg(client, "e2e_player@questarena.dev", "e2e_player")

    pro = client.post("/api/v1/billing/checkout", json={"tier": "pro"}, headers=owner_h)
    assert pro.status_code == 200
    assert pro.json()["tier"] == "pro"

    # 2. Organization & Private Challenge
    org = client.post("/api/v1/organizations", json={"name": "E2E Labs"}, headers=owner_h).json()
    assert client.post("/api/v1/organizations/join", json={"invite_code": org["invite_code"]}, headers=player_h).status_code == 200

    priv_ch = client.post(
        f"/api/v1/organizations/{org['id']}/challenges",
        json={
            "title": "E2E Coding Challenge",
            "description": "Multiply input by 3.",
            "category": "coding",
            "xp_reward": 200,
            "config": {"test_cases": [{"input": "4\n", "expected_output": "12"}]},
        },
        headers=owner_h,
    ).json()

    # 3. Coding Sandbox Submission + Gamification XP
    sub = client.post(
        f"/api/v1/challenges/{priv_ch['id']}/submissions",
        json={"payload": {"language": "python", "code": "print(int(input()) * 3)"}},
        headers=player_h,
    )
    assert sub.status_code == 201
    assert sub.json()["passed"] is True

    # 4. Teams & Tournament
    t1 = client.post("/api/v1/teams", json={"name": "E2E Titans"}, headers=player_h).json()
    t2 = client.post("/api/v1/teams", json={"name": "E2E Voyagers"}, headers=owner_h).json()
    tour = client.post("/api/v1/tournaments", json={"title": "E2E Grand Prix", "xp_prize": 300}, headers=owner_h).json()
    client.post(f"/api/v1/tournaments/{tour['id']}/register", json={"team_id": t1["id"]}, headers=player_h)
    client.post(f"/api/v1/tournaments/{tour['id']}/register", json={"team_id": t2["id"]}, headers=owner_h)
    matches = client.post(f"/api/v1/tournaments/{tour['id']}/start", headers=owner_h).json()
    client.post(
        f"/api/v1/tournaments/{tour['id']}/matches/{matches[0]['id']}/result",
        json={"winner_team_id": t1["id"], "score_a": 2, "score_b": 0},
        headers=owner_h,
    )

    # Player now has 200 (challenge) + 300 (tournament) = 500 XP -> Level 2
    me = client.get("/api/v1/auth/me", headers=player_h).json()
    assert me["xp"] == 500
    assert me["level"] == 2

    # 5. AI Studio & Org Analytics
    assert client.get("/api/v1/ai/recommendations", headers=player_h).status_code == 200
    analytics = client.get(f"/api/v1/organizations/{org['id']}/analytics", headers=owner_h).json()
    assert analytics["pass_rate_percent"] == 100.0
