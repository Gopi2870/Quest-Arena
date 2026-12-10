from fastapi.testclient import TestClient


def test_batch8_cross_subsystem_regression(client: TestClient):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "b8reg@example.com",
            "username": "b8reg",
            "password": "Password123!",
            "full_name": "Batch8 Reg",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    arena_stats = client.get("/api/v1/arena/stats")
    assert arena_stats.status_code == 200
    assert arena_stats.json()["total_rooms"] >= 2

    room_sum = client.get("/api/v1/arena/rooms/BLITZ-1/summary")
    assert room_sum.status_code == 200
    assert room_sum.json()["code"] == "BLITZ-1"

    assert client.get("/api/v1/snippets/popular").status_code == 200
    assert "total_public_snippets" in client.get("/api/v1/snippets/stats").json()

    assert client.get("/api/v1/study-rooms/my", headers=headers).json() == []
    assert "total_mentors" in client.get("/api/v1/mentorship/stats").json()
    assert client.get("/api/v1/mentorship/my-summary", headers=headers).json()["is_mentor"] is False

    assert client.get("/api/v1/solutions/my", headers=headers).json() == []
    assert client.get("/api/v1/solutions/my/stats", headers=headers).json()["total_published"] == 0
    assert client.get("/api/v1/solutions/top").status_code == 200

    assert client.get("/api/v1/webhooks/summary", headers=headers).json()["total_endpoints"] == 0
    assert client.get("/api/v1/billing/summary", headers=headers).json()["tier"] == "free"
