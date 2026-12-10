def _reg(client, email: str, username: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_learning_path_step_completion_and_mentor_history_clear(client):
    h1 = _reg(client, "ai_u1_pr43@questarena.dev", "ai_u1_pr43")
    h2 = _reg(client, "ai_u2_pr43@questarena.dev", "ai_u2_pr43")

    lp = client.post(
        "/api/v1/ai/learning-paths",
        json={"goal": "Master Dynamic Programming", "target_category": "coding"},
        headers=h1,
    )
    assert lp.status_code == 201
    lp_id = lp.json()["id"]
    total_steps = len(lp.json()["steps"])
    assert total_steps >= 1

    # Non-owner blocked (404)
    assert (
        client.post(
            f"/api/v1/ai/learning-paths/{lp_id}/complete-step",
            json={"step_index": 0},
            headers=h2,
        ).status_code
        == 404
    )

    # Complete step 0 -> progress_percent > 0
    done = client.post(
        f"/api/v1/ai/learning-paths/{lp_id}/complete-step",
        json={"step_index": 0},
        headers=h1,
    )
    assert done.status_code == 200
    assert done.json()["progress_percent"] > 0

    # Mentor chat + history clear
    assert client.post("/api/v1/ai/mentor/chat", json={"message": "Explain BFS"}, headers=h1).status_code == 201
    assert len(client.get("/api/v1/ai/mentor/history", headers=h1).json()) == 2
    cleared = client.delete("/api/v1/ai/mentor/history", headers=h1)
    assert cleared.status_code == 200
    assert cleared.json()["deleted"] == 2
    assert len(client.get("/api/v1/ai/mentor/history", headers=h1).json()) == 0

    # Owner deletes learning path
    assert client.delete(f"/api/v1/ai/learning-paths/{lp_id}", headers=h1).status_code == 204
