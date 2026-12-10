from fastapi.testclient import TestClient


def test_batch6_cross_subsystem_regression(client: TestClient):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "b6reg@example.com",
            "username": "b6reg",
            "password": "Password123!",
            "full_name": "Batch6 Reg",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    lb_me = client.get("/api/v1/gamification/leaderboard/me", headers=headers)
    assert lb_me.status_code == 200
    assert lb_me.json()["rank"] >= 1
    assert lb_me.json()["total_users"] >= 1

    lb_sum = client.get("/api/v1/gamification/leaderboard/summary")
    assert lb_sum.status_code == 200
    assert "total_active_users" in lb_sum.json()

    apt_hist = client.get("/api/v1/aptitude/history/my", headers=headers)
    assert apt_hist.status_code == 200
    assert isinstance(apt_hist.json(), list)

    apt_lb = client.get("/api/v1/aptitude/leaderboard")
    assert apt_lb.status_code == 200
    assert isinstance(apt_lb.json(), list)

    ai_hist = client.get("/api/v1/ai/code-review/history", headers=headers)
    assert ai_hist.status_code == 200
    assert isinstance(ai_hist.json(), list)

    sec = client.get("/api/v1/auth/security-overview", headers=headers)
    assert sec.status_code == 200
    assert sec.json()["mfa_enabled"] is False
    assert sec.json()["active_sessions_count"] >= 1
