def test_period_leaderboards_trends_speed_accuracy_and_json_report(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "analytics_v12@questarena.dev",
            "username": "analyticsv12",
            "password": "Password123!",
            "full_name": "Analytics V12",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    # Earn XP via daily check-in so weekly/monthly leaderboard has persisted records
    chk = client.post("/api/v1/rewards/daily-checkin", headers=headers)
    assert chk.status_code == 200

    weekly = client.get("/api/v1/analytics/leaderboards/period?period=weekly")
    assert weekly.status_code == 200
    assert weekly.json()["days"] == 7
    assert any(e["username"] == "analyticsv12" and e["period_xp"] >= 25 for e in weekly.json()["entries"])

    monthly = client.get("/api/v1/analytics/leaderboards/period?period=monthly")
    assert monthly.status_code == 200
    assert monthly.json()["days"] == 30

    trends = client.get("/api/v1/analytics/platform/trends?days=14")
    assert trends.status_code == 200
    assert "completion_rate_percent" in trends.json()

    sa = client.get("/api/v1/analytics/user/speed-accuracy", headers=headers)
    assert sa.status_code == 200
    assert sa.json()["user_id"] == reg.json()["user"]["id"]

    report = client.get("/api/v1/analytics/export/report.json", headers=headers)
    assert report.status_code == 200
    assert report.json()["user"]["username"] == "analyticsv12"
