def _reg(client, email: str, username: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_question_bank_bulk_import_stats_filter_and_delete(client):
    h_author = _reg(client, "qb_author@questarena.dev", "qb_author")
    h_other = _reg(client, "qb_other@questarena.dev", "qb_other")

    bulk = client.post(
        "/api/v1/question-bank/bulk-import",
        json={
            "items": [
                {
                    "category": "quiz",
                    "difficulty": "hard",
                    "topic": "Graphs",
                    "prompt": "Time complexity of Dijkstra with binary heap?",
                    "question_type": "single",
                    "options": ["O(V^2)", "O((V+E) log V)"],
                    "correct_answer": "O((V+E) log V)",
                },
                {
                    "category": "aptitude",
                    "difficulty": "easy",
                    "topic": "Percentages",
                    "prompt": "What is 25% of 200?",
                    "question_type": "single",
                    "options": ["25", "50"],
                    "correct_answer": "50",
                },
                {
                    "category": "quiz",
                    "difficulty": "medium",
                    "topic": "Invalid",
                    "prompt": "Missing options item",
                    "question_type": "single",
                    "options": ["OnlyOne"],
                    "correct_answer": "OnlyOne",
                },
            ]
        },
        headers=h_author,
    )
    assert bulk.status_code == 201
    body = bulk.json()
    assert body["imported_count"] == 2
    assert len(body["skipped"]) == 1

    stats = client.get("/api/v1/question-bank/stats")
    assert stats.status_code == 200
    assert stats.json()["total"] >= 2
    assert stats.json()["by_difficulty"]["hard"] >= 1

    hard_list = client.get("/api/v1/question-bank?difficulty=hard")
    assert hard_list.status_code == 200
    assert all(q["difficulty"] == "hard" for q in hard_list.json())

    created_id = body["created_ids"][0]
    assert client.delete(f"/api/v1/question-bank/{created_id}", headers=h_other).status_code == 403
    assert client.delete(f"/api/v1/question-bank/{created_id}", headers=h_author).status_code == 204
    assert client.delete(f"/api/v1/question-bank/{created_id}", headers=h_author).status_code == 404
