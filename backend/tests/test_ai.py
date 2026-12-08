def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_ai_recommendations_feedback_and_quiz_generator(client):
    h = _reg(client, "aiuser@questarena.dev", "aiuser")

    # Create two challenges
    c1 = client.post(
        "/api/v1/challenges",
        json={
            "title": "Binary Search Basics",
            "description": "Implement binary search in Python.",
            "category": "coding",
            "difficulty": "easy",
        },
        headers=h,
    ).json()
    client.post(
        "/api/v1/challenges",
        json={
            "title": "System Design Quiz",
            "description": "Test distributed systems knowledge.",
            "category": "quiz",
            "difficulty": "hard",
        },
        headers=h,
    )

    # Recommendations
    recs = client.get("/api/v1/ai/recommendations", headers=h)
    assert recs.status_code == 200
    assert len(recs.json()["recommendations"]) == 2
    assert recs.json()["recommendations"][0]["challenge_id"] == c1["id"]

    # Feedback
    fb = client.post(
        "/api/v1/ai/feedback",
        json={"category": "coding", "challenge_prompt": "Two Sum", "submission_text": "for x in nums: pass"},
        headers=h,
    )
    assert fb.status_code == 200
    assert "suggestions" in fb.json()

    # Quiz Generator
    qg = client.post(
        "/api/v1/ai/generate-quiz",
        json={"topic": "Graph Algorithms", "difficulty": "medium", "count": 4},
        headers=h,
    )
    assert qg.status_code == 200
    assert len(qg.json()["questions"]) == 4

    # History logged
    hist = client.get("/api/v1/ai/history", headers=h)
    assert hist.status_code == 200
    assert len(hist.json()) == 2
