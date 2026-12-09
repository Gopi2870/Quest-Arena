def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return res.json()["user"]["id"], {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_matchmaking_elo_and_question_bank(client):
    u1, h1 = _reg(client, "mm1@questarena.dev", "duelist1")
    u2, h2 = _reg(client, "mm2@questarena.dev", "duelist2")

    # Player 1 queues -> queued; Player 2 queues -> matched!
    q1 = client.post("/api/v1/matchmaking/queue", json={"category": "quiz"}, headers=h1)
    assert q1.json()["status"] == "queued"

    q2 = client.post("/api/v1/matchmaking/queue", json={"category": "quiz"}, headers=h2)
    assert q2.json()["status"] == "matched"
    assert q2.json()["room_code"].startswith("DUEL-")

    # Elo duel result
    duel = client.post(
        "/api/v1/matchmaking/duel-result",
        json={"opponent_id": u2, "won": True},
        headers=h1,
    )
    assert duel.status_code == 200
    assert duel.json()["winner_elo"] > 1200
    assert duel.json()["loser_elo"] < 1200

    lb = client.get("/api/v1/matchmaking/elo-leaderboard").json()
    assert lb[0]["username"] == "duelist1"

    # Question bank create & clone into quiz challenge
    qb = client.post(
        "/api/v1/question-bank",
        json={
            "category": "quiz",
            "difficulty": "medium",
            "topic": "Databases",
            "prompt": "Which index structure is standard in PostgreSQL?",
            "options": ["B-Tree", "Trie", "SkipList"],
            "correct_answer": "B-Tree",
            "explanation": "B-Tree is the default index type in PostgreSQL.",
        },
        headers=h1,
    )
    assert qb.status_code == 201
    qid = qb.json()["id"]

    ch = client.post(
        "/api/v1/challenges",
        json={"title": "DB Quiz", "description": "Database internals quiz.", "category": "quiz"},
        headers=h1,
    ).json()

    cloned = client.post(f"/api/v1/question-bank/{qid}/clone-to-challenge/{ch['id']}", headers=h1)
    assert cloned.status_code == 200
    assert cloned.json()["total_questions"] == 1
