from fastapi.testclient import TestClient


def test_batch9_cross_subsystem_regression(client: TestClient):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "b9reg@example.com",
            "username": "b9reg",
            "password": "Password123!",
            "full_name": "Batch9 Reg",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    assert client.get("/api/v1/question-bank/random-set").status_code == 200
    assert client.get("/api/v1/question-bank/my", headers=headers).json() == []

    assert client.get("/api/v1/gamification/ledger/history", headers=headers).json()["total"] == 0
    assert len(client.get("/api/v1/gamification/rewards/popular").json()) >= 1

    assert client.get("/api/v1/portfolio/certificates/my", headers=headers).json() == []
    assert any(r["username"] == "b9reg" for r in client.get("/api/v1/portfolio/directory").json())

    assert client.get("/api/v1/ai/my-interactions", headers=headers).json() == []
    assert client.get("/api/v1/ai/my-summary", headers=headers).json()["total_interactions"] == 0

    assert "queued_players" in client.get("/api/v1/matchmaking/stats").json()
    assert client.get("/api/v1/matchmaking/rating/me", headers=headers).json()["elo"] == 1200

    assert client.get("/api/v1/designs/submissions/my", headers=headers).json() == []
    assert client.get("/api/v1/designs/submissions/my/summary", headers=headers).json()["total_submissions"] == 0
