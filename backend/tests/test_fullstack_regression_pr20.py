def test_fullstack_cross_module_journey_regression(client):
    # 1. Health & Auth lifecycle
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    org_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "e2e_org@questarena.dev",
            "username": "e2e_org",
            "password": "Password123",
            "role": "organizer",
        },
    )
    assert org_reg.status_code == 201
    org_headers = {"Authorization": f"Bearer {org_reg.json()['tokens']['access_token']}"}

    user_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "e2e_player@questarena.dev",
            "username": "e2e_player",
            "password": "Password123",
            "role": "participant",
        },
    )
    assert user_reg.status_code == 201
    refresh_token = user_reg.json()["tokens"]["refresh_token"]

    # Refresh rotation
    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert refreshed.status_code == 200
    user_headers = {"Authorization": f"Bearer {refreshed.json()['access_token']}"}

    # 2. Challenge creation, publish transition, eligibility, and timed quiz session
    ch_res = client.post(
        "/api/v1/challenges",
        json={
            "title": "PR20 Fullstack Quiz",
            "description": "End-to-end regression quiz",
            "category": "quiz",
            "difficulty": "easy",
            "xp_reward": 100,
            "time_limit_minutes": 15,
            "config": {
                "questions": [
                    {
                        "id": "q1",
                        "prompt": "HTTP status for Created?",
                        "type": "single",
                        "options": ["200", "201", "204", "404"],
                        "correct_answer": "201",
                    },
                    {
                        "id": "q2",
                        "prompt": "HTTP status for Forbidden?",
                        "type": "single",
                        "options": ["401", "403", "404", "500"],
                        "correct_answer": "403",
                    },
                ]
            },
        },
        headers=org_headers,
    )
    assert ch_res.status_code == 201
    ch_id = ch_res.json()["id"]

    # Transition draft -> published
    trans_res = client.post(
        f"/api/v1/challenges/{ch_id}/transition?target_status=published",
        headers=org_headers,
    )
    assert trans_res.status_code == 200

    elig_res = client.get(f"/api/v1/challenges/{ch_id}/eligibility", headers=user_headers)
    assert elig_res.status_code == 200
    assert elig_res.json()["eligible"] is True

    reg_ch = client.post(f"/api/v1/challenges/{ch_id}/register", headers=user_headers)
    assert reg_ch.status_code in (200, 201)

    start_quiz = client.post(
        "/api/v1/quiz/sessions/start",
        json={"challenge_id": ch_id, "randomize": False},
        headers=user_headers,
    )
    assert start_quiz.status_code in (200, 201)
    session_id = start_quiz.json()["session_id"]

    save_ans = client.put(
        f"/api/v1/quiz/sessions/{session_id}/answers",
        json={"answers": {"q1": "201", "q2": "403"}},
        headers=user_headers,
    )
    assert save_ans.status_code == 200

    submit_quiz = client.post(
        f"/api/v1/quiz/sessions/{session_id}/submit",
        headers=user_headers,
    )
    assert submit_quiz.status_code == 200
    assert submit_quiz.json()["score"] == 100.0

    # 3. Aptitude practice start, submit, analytics & recommendations
    apt_start = client.post(
        "/api/v1/aptitude/practice/start",
        json={"domain": "numerical", "difficulty": "medium", "question_count": 2},
        headers=user_headers,
    )
    assert apt_start.status_code == 201
    apt_session_id = apt_start.json()["session_id"]
    apt_answers = {q["id"]: q["options"][0] for q in apt_start.json()["questions"]}

    apt_res = client.post(
        f"/api/v1/aptitude/practice/{apt_session_id}/submit",
        json={"answers": apt_answers, "duration_seconds": 30},
        headers=user_headers,
    )
    assert apt_res.status_code == 200

    apt_analytics = client.get("/api/v1/aptitude/analytics/my", headers=user_headers)
    assert apt_analytics.status_code == 200
    assert "weakest_domain" in apt_analytics.json()

    apt_recs = client.get("/api/v1/aptitude/recommendations/my", headers=user_headers)
    assert apt_recs.status_code == 200
    assert len(apt_recs.json()["recommendations"]) >= 1

    # 4. AI recommendations + history + feedback
    ai_rec = client.get(
        "/api/v1/ai/recommendations?limit=10",
        headers=user_headers,
    )
    assert ai_rec.status_code == 200
    interaction_id = ai_rec.json()["interaction_id"]

    ai_hist = client.get("/api/v1/ai/recommendations/history", headers=user_headers)
    assert ai_hist.status_code == 200
    assert len(ai_hist.json()) >= 1

    ai_fb = client.post(
        "/api/v1/ai/recommendations/feedback",
        json={"interaction_id": interaction_id, "helpful": True, "rating": 5, "notes": "Accurate"},
        headers=user_headers,
    )
    assert ai_fb.status_code == 201

    # 5. Gamification ledger integrity & leaderboard
    ledger = client.get("/api/v1/gamification/ledger/verify", headers=user_headers)
    assert ledger.status_code == 200
    assert ledger.json()["balanced"] is True

    lb = client.get("/api/v1/gamification/leaderboard", headers=user_headers)
    assert lb.status_code == 200
    assert any(row["username"] == "e2e_player" for row in lb.json())
