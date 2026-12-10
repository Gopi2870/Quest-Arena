def test_batch5_cross_subsystem_regression(client):
    r1 = client.post(
        "/api/v1/auth/register",
        json={"email": "b5_u1@questarena.dev", "username": "b5_u1", "password": "Password123"},
    )
    assert r1.status_code == 201
    h1 = {"Authorization": f"Bearer {r1.json()['tokens']['access_token']}"}

    # 1. Bookmarks filter & comment
    assert isinstance(client.get("/api/v1/challenges/bookmarks/my?category=coding", headers=h1).json(), list)

    # 2. Evaluator workload
    wl = client.get("/api/v1/evaluator/workload", headers=h1)
    assert wl.status_code == 200
    assert "completed_reviews" in wl.json()

    # 3. Learning path step completion
    lp = client.post(
        "/api/v1/ai/learning-paths",
        json={"goal": "Batch 5 Graphs", "target_category": "coding"},
        headers=h1,
    )
    assert lp.status_code == 201
    lp_id = lp.json()["id"]
    step = client.post(f"/api/v1/ai/learning-paths/{lp_id}/complete-step", json={"step_index": 0}, headers=h1)
    assert step.status_code == 200
    assert step.json()["progress_percent"] > 0

    # 4. Jobs stats
    assert client.get("/api/v1/jobs/stats", headers=h1).status_code == 200

    # 5. Security text scan
    scan = client.post("/api/v1/security/v2/scan-text", json={"content": "print('hello')"}, headers=h1)
    assert scan.status_code == 200
    assert scan.json()["safe"] is True

    # 6. Rewards check-in history & referral leaderboard
    assert client.post("/api/v1/rewards/daily-checkin", headers=h1).status_code == 200
    assert len(client.get("/api/v1/rewards/checkins/history", headers=h1).json()) == 1
    assert client.get("/api/v1/rewards/referrals/leaderboard").status_code == 200

    # 7. System readiness & version
    ready = client.get("/api/v1/system/health/ready")
    assert ready.status_code == 200
    assert isinstance(ready.json()["checks"]["db_latency_ms"], float)
    assert client.get("/api/v1/system/version").json()["app"] == "QuestArena"
