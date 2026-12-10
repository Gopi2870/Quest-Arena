from fastapi.testclient import TestClient


def test_batch10_cross_subsystem_regression(client: TestClient):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "b10reg@example.com",
            "username": "b10reg",
            "password": "Password123!",
            "full_name": "Batch10 Reg",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    assert isinstance(client.get("/api/v1/seasons/active").json(), list)
    assert client.get("/api/v1/seasons/my-history", headers=headers).json() == []

    assert client.get("/api/v1/communications/messages/unread-count", headers=headers).json() == {
        "unread_messages": 0
    }
    assert client.get("/api/v1/rewards/referrals/my", headers=headers).json() == []

    assert client.get("/api/v1/coding/my-stats", headers=headers).json()["total_submissions"] == 0
    assert client.get("/api/v1/coding/my-submissions", headers=headers).json() == []

    assert client.get("/api/v1/quiz/sessions/my-stats", headers=headers).json()["total_sessions"] == 0
    assert client.get("/api/v1/jobs/my", headers=headers).json() == []

    chk = client.get("/api/v1/security/v2/my-checklist", headers=headers)
    assert chk.status_code == 200
    assert chk.json()["score"] == 50
