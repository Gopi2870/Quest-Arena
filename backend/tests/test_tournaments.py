def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_teams_and_single_elimination_tournament_lifecycle(client):
    h1 = _reg(client, "cap1@questarena.dev", "cap1")
    h2 = _reg(client, "cap2@questarena.dev", "cap2")
    h3 = _reg(client, "member1@questarena.dev", "mem1")

    t1 = client.post("/api/v1/teams", json={"name": "Alpha Squad"}, headers=h1).json()
    t2 = client.post("/api/v1/teams", json={"name": "Beta Force"}, headers=h2).json()

    # Member joins Alpha Squad via invite code
    joined = client.post("/api/v1/teams/join", json={"invite_code": t1["invite_code"]}, headers=h3)
    assert joined.status_code == 200
    assert joined.json()["id"] == t1["id"]

    # Create tournament
    tour = client.post(
        "/api/v1/tournaments",
        json={"title": "Winter Coding Cup", "format": "single_elimination", "xp_prize": 750},
        headers=h1,
    ).json()

    r1 = client.post(f"/api/v1/tournaments/{tour['id']}/register", json={"team_id": t1["id"]}, headers=h1)
    r2 = client.post(f"/api/v1/tournaments/{tour['id']}/register", json={"team_id": t2["id"]}, headers=h2)
    assert r1.status_code == 201
    assert r2.status_code == 201

    # Start tournament -> 1 final match
    matches = client.post(f"/api/v1/tournaments/{tour['id']}/start", headers=h1).json()
    assert len(matches) == 1

    # Report Alpha Squad as winner
    res = client.post(
        f"/api/v1/tournaments/{tour['id']}/matches/{matches[0]['id']}/result",
        json={"winner_team_id": t1["id"], "score_a": 3, "score_b": 1},
        headers=h1,
    )
    assert res.status_code == 200
    assert res.json()["winner_team_id"] == t1["id"]

    detail = client.get(f"/api/v1/tournaments/{tour['id']}").json()
    assert detail["status"] == "completed"
    assert detail["winner_team_id"] == t1["id"]

    # Both Alpha Squad members received 750 XP
    assert client.get("/api/v1/auth/me", headers=h1).json()["xp"] == 750
    assert client.get("/api/v1/auth/me", headers=h3).json()["xp"] == 750
