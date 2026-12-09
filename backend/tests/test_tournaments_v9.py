def test_tournament_league_table_analytics_and_prize_idempotency(client):
    reg1 = client.post(
        "/api/v1/auth/register",
        json={
            "email": "tourn_v9_a@questarena.dev",
            "username": "tournv9a",
            "password": "Password123!",
            "full_name": "Tourn V9 A",
        },
    )
    reg2 = client.post(
        "/api/v1/auth/register",
        json={
            "email": "tourn_v9_b@questarena.dev",
            "username": "tournv9b",
            "password": "Password123!",
            "full_name": "Tourn V9 B",
        },
    )
    h1 = {"Authorization": f"Bearer {reg1.json()['tokens']['access_token']}"}
    h2 = {"Authorization": f"Bearer {reg2.json()['tokens']['access_token']}"}

    t1 = client.post("/api/v1/teams", json={"name": "V9 Alpha"}, headers=h1).json()["id"]
    t2 = client.post("/api/v1/teams", json={"name": "V9 Beta"}, headers=h2).json()["id"]

    tourn = client.post(
        "/api/v1/tournaments",
        json={"title": "V9 Cup", "format": "single_elimination", "max_teams": 4, "xp_prize": 300},
        headers=h1,
    )
    assert tourn.status_code == 201
    tid = tourn.json()["id"]

    assert client.post(f"/api/v1/tournaments/{tid}/register", json={"team_id": t1}, headers=h1).status_code == 201
    assert client.post(f"/api/v1/tournaments/{tid}/register", json={"team_id": t2}, headers=h2).status_code == 201
    assert client.post(f"/api/v1/tournaments/{tid}/start", headers=h1).status_code == 200

    detail = client.get(f"/api/v1/tournaments/{tid}").json()
    match_id = detail["matches"][0]["id"]
    assert (
        client.post(
            f"/api/v1/tournaments/{tid}/matches/{match_id}/result",
            json={"winner_team_id": t1, "score_a": 100, "score_b": 40},
            headers=h1,
        ).status_code
        == 200
    )

    league = client.get(f"/api/v1/tournaments/{tid}/league-table")
    assert league.status_code == 200
    standings = league.json()["standings"]
    assert standings[0]["team_id"] == t1
    assert standings[0]["points"] == 3
    assert standings[0]["score_diff"] == 60

    analytics = client.get(f"/api/v1/tournaments/{tid}/analytics")
    assert analytics.status_code == 200
    assert analytics.json()["completion_rate_percent"] == 100.0
    assert analytics.json()["winner_team_id"] == t1

    # Prize distribution idempotent
    p1 = client.post(f"/api/v1/tournaments/{tid}/distribute-prizes", headers=h1)
    assert p1.status_code == 200
    p2 = client.post(f"/api/v1/tournaments/{tid}/distribute-prizes", headers=h1)
    assert p2.status_code == 200
    assert p2.json()["newly_awarded_user_ids"] == []
