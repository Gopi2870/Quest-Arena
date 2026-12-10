def _reg(client, email: str, username: str) -> tuple[dict[str, str], int]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    assert res.status_code == 201
    data = res.json()
    return {"Authorization": f"Bearer {data['tokens']['access_token']}"}, data["user"]["id"]


def test_mentorship_availability_accept_and_session_goals(client):
    h_mentor, mentor_id = _reg(client, "mentor_pr25@questarena.dev", "mentor_pr25")
    h_mentee, _ = _reg(client, "mentee_pr25@questarena.dev", "mentee_pr25")
    h_outsider, _ = _reg(client, "outsider_pr25@questarena.dev", "outsider_pr25")

    assert (
        client.post(
            "/api/v1/mentorship/become-mentor",
            json={"headline": "Algorithms & System Design Mentor", "specialties": ["coding", "system-design"]},
            headers=h_mentor,
        ).status_code
        == 201
    )

    # Toggle availability off -> request blocked (400)
    assert client.post("/api/v1/mentorship/availability", json={"is_available": False}, headers=h_mentor).status_code == 200
    blocked = client.post(
        "/api/v1/mentorship/sessions",
        json={"mentor_user_id": mentor_id, "topic": "Dynamic Programming"},
        headers=h_mentee,
    )
    assert blocked.status_code == 400

    # Toggle availability on -> request succeeds
    assert client.post("/api/v1/mentorship/availability", json={"is_available": True}, headers=h_mentor).status_code == 200
    sess = client.post(
        "/api/v1/mentorship/sessions",
        json={"mentor_user_id": mentor_id, "topic": "Dynamic Programming"},
        headers=h_mentee,
    )
    assert sess.status_code == 201
    sess_id = sess.json()["id"]

    # Mentee cannot accept (403); mentor accepts
    assert client.post(f"/api/v1/mentorship/sessions/{sess_id}/accept", headers=h_mentee).status_code == 403
    acc = client.post(f"/api/v1/mentorship/sessions/{sess_id}/accept", headers=h_mentor)
    assert acc.status_code == 200
    assert acc.json()["status"] == "accepted"

    # Outsider blocked from goals (403)
    assert client.get(f"/api/v1/mentorship/sessions/{sess_id}/goals", headers=h_outsider).status_code == 403
    assert (
        client.post(
            f"/api/v1/mentorship/sessions/{sess_id}/goals",
            json={"title": "Intrude"},
            headers=h_outsider,
        ).status_code
        == 403
    )

    # Mentee adds goal, mentor toggles it completed
    g = client.post(
        f"/api/v1/mentorship/sessions/{sess_id}/goals",
        json={"title": "Solve 3 knapsack problems"},
        headers=h_mentee,
    )
    assert g.status_code == 201
    goal_id = g.json()["id"]

    toggled = client.post(f"/api/v1/mentorship/sessions/{sess_id}/goals/{goal_id}/toggle", headers=h_mentor)
    assert toggled.status_code == 200
    assert toggled.json()["completed"] is True

    goals = client.get(f"/api/v1/mentorship/sessions/{sess_id}/goals", headers=h_mentee)
    assert goals.status_code == 200
    assert len(goals.json()) == 1
