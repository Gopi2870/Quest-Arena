def test_ai_code_review_history_and_quality_trend(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "cr_pr55@questarena.dev", "username": "cr_pr55", "password": "Password123"},
    )
    assert reg.status_code == 201
    h = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    # Empty trend
    empty = client.get("/api/v1/ai/code-review/trend", headers=h)
    assert empty.status_code == 200
    assert empty.json()["reviews_count"] == 0

    # Two reviews
    assert (
        client.post(
            "/api/v1/ai/code-review",
            json={"language": "python", "code": "x = 1"},
            headers=h,
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/ai/code-review",
            json={
                "language": "python",
                "code": "def add(a: int, b: int) -> int:\n    '''Add two numbers.'''\n    return a + b\n",
            },
            headers=h,
        ).status_code
        == 200
    )

    hist = client.get("/api/v1/ai/code-review/history", headers=h)
    assert hist.status_code == 200
    assert len(hist.json()) == 2

    trend = client.get("/api/v1/ai/code-review/trend", headers=h)
    assert trend.status_code == 200
    assert trend.json()["reviews_count"] == 2
    assert trend.json()["average_score"] > 0
