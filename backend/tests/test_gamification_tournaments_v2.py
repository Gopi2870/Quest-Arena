def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_category_leaderboard_daily_quests_team_chat_and_standings(client):
    h1 = _reg(client, "gt1@questarena.dev", "gt_alpha")
    h2 = _reg(client, "gt2@questarena.dev", "gt_beta")

    # Coding challenge pass -> category leaderboard
    ch = client.post(
        "/api/v1/challenges",
        json={
            "title": "Cat LB Coding",
            "description": "Print 99 to standard output.",
            "category": "coding",
            "config": {"test_cases": [{"input": "", "expected_output": "99"}]},
        },
        headers=h1,
    ).json()
    client.post(
        f"/api/v1/challenges/{ch['id']}/submissions",
        json={"payload": {"language": "python", "code": "print(99)"}},
        headers=h1,
    )

    cat_lb = client.get("/api/v1/gamification/leaderboard/category/coding")
    assert cat_lb.status_code == 200
    assert cat_lb.json()[0]["username"] == "gt_alpha"
    assert cat_lb.json()[0]["passed_count"] == 1

    dq = client.get("/api/v1/gamification/daily-quests", headers=h1)
    assert dq.status_code == 200
    assert dq.json()["quests"][0]["progress"] == 1

    # Team roster, messages & leave
    t1 = client.post("/api/v1/teams", json={"name": "Squad One"}, headers=h1).json()
    t2 = client.post("/api/v1/teams", json={"name": "Squad Two"}, headers=h2).json()
    client.post("/api/v1/teams/join", json={"invite_code": t1["invite_code"]}, headers=h2)

    assert len(client.get(f"/api/v1/teams/{t1['id']}/members").json()) == 2
    msg = client.post(f"/api/v1/teams/{t1['id']}/messages", json={"body": "Ready for finals!"}, headers=h2)
    assert msg.status_code == 201
    assert len(client.get(f"/api/v1/teams/{t1['id']}/messages", headers=h1).json()) == 1

    assert client.post(f"/api/v1/teams/{t1['id']}/leave", headers=h2).status_code == 200
    assert len(client.get(f"/api/v1/teams/{t1['id']}/members").json()) == 1

    # Round-robin tournament standings
    tour = client.post(
        "/api/v1/tournaments",
        json={"title": "RR Cup", "format": "round_robin"},
        headers=h1,
    ).json()
    client.post(f"/api/v1/tournaments/{tour['id']}/register", json={"team_id": t1["id"]}, headers=h1)
    client.post(f"/api/v1/tournaments/{tour['id']}/register", json={"team_id": t2["id"]}, headers=h2)
    matches = client.post(f"/api/v1/tournaments/{tour['id']}/start", headers=h1).json()
    client.post(
        f"/api/v1/tournaments/{tour['id']}/matches/{matches[0]['id']}/result",
        json={"winner_team_id": t1["id"], "score_a": 2, "score_b": 0},
        headers=h1,
    )
    standings = client.get(f"/api/v1/tournaments/{tour['id']}/standings").json()
    assert standings[0]["team_id"] == t1["id"]
    assert standings[0]["points"] == 3
