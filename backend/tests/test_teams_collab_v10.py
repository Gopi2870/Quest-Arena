def test_team_join_requests_leaderboard_and_performance(client):
    cap_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "cap_v10@questarena.dev",
            "username": "capv10",
            "password": "Password123!",
            "full_name": "Captain V10",
        },
    )
    app_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "app_v10@questarena.dev",
            "username": "appv10",
            "password": "Password123!",
            "full_name": "Applicant V10",
        },
    )
    h_cap = {"Authorization": f"Bearer {cap_reg.json()['tokens']['access_token']}"}
    h_app = {"Authorization": f"Bearer {app_reg.json()['tokens']['access_token']}"}

    team = client.post("/api/v1/teams", json={"name": "Squad V10"}, headers=h_cap)
    assert team.status_code == 201
    team_id = team.json()["id"]

    req = client.post(
        f"/api/v1/teams/{team_id}/join-requests",
        json={"message": "Ready for coding battles!"},
        headers=h_app,
    )
    assert req.status_code == 201
    req_id = req.json()["id"]

    pending = client.get(f"/api/v1/teams/{team_id}/join-requests", headers=h_cap)
    assert pending.status_code == 200
    assert len(pending.json()) == 1

    approved = client.post(
        f"/api/v1/teams/{team_id}/join-requests/{req_id}/review",
        json={"approve": True},
        headers=h_cap,
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    perf = client.get(f"/api/v1/teams/{team_id}/performance")
    assert perf.status_code == 200
    assert perf.json()["member_count"] == 2

    lb = client.get("/api/v1/teams/leaderboard")
    assert lb.status_code == 200
    assert any(row["team_id"] == team_id for row in lb.json())
