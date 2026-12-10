from fastapi.testclient import TestClient


def test_batch7_cross_subsystem_regression(client: TestClient):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "b7reg@example.com",
            "username": "b7reg",
            "password": "Password123!",
            "full_name": "Batch7 Reg",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    t_matches = client.get("/api/v1/tournaments/v2/my-matches", headers=headers)
    assert t_matches.status_code == 200
    assert t_matches.json() == []

    t_stats = client.get("/api/v1/tournaments/v2/my-stats", headers=headers)
    assert t_stats.status_code == 200
    assert t_stats.json()["matches_played"] == 0

    team_dir = client.get("/api/v1/teams/directory")
    assert team_dir.status_code == 200
    assert isinstance(team_dir.json(), list)

    team_reqs = client.get("/api/v1/teams/my-requests", headers=headers)
    assert team_reqs.status_code == 200
    assert team_reqs.json() == []

    eval_assign = client.get("/api/v1/evaluator/my-assignments", headers=headers)
    assert eval_assign.status_code == 200
    assert eval_assign.json() == []

    eval_rev = client.get("/api/v1/evaluator/my-reviews", headers=headers)
    assert eval_rev.status_code == 200
    assert eval_rev.json() == []

    digest = client.get("/api/v1/notifications/digest", headers=headers)
    assert digest.status_code == 200
    assert "unread_count" in digest.json()

    summary = client.get("/api/v1/analytics/user/summary", headers=headers)
    assert summary.status_code == 200
    assert summary.json()["username"] == "b7reg"

    diff = client.get("/api/v1/analytics/user/difficulty-breakdown", headers=headers)
    assert diff.status_code == 200
    assert diff.json() == []
