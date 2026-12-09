def test_aptitude_domains_practice_scoring_and_analytics(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "aptitude_v5@questarena.dev",
            "username": "aptitudev5",
            "password": "Password123!",
            "full_name": "Aptitude V5",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    domains = client.get("/api/v1/aptitude/domains")
    assert domains.status_code == 200
    domain_ids = {d["id"] for d in domains.json()}
    assert {"numerical", "logical", "verbal", "analytical", "data_interpretation"}.issubset(domain_ids)

    start = client.post(
        "/api/v1/aptitude/practice/start",
        json={"domain": "numerical", "difficulty": "medium", "question_count": 2},
        headers=headers,
    )
    assert start.status_code == 201
    session_id = start.json()["session_id"]
    questions = start.json()["questions"]
    assert len(questions) == 2
    assert "correct_answer" not in questions[0]

    # Submit first option for each question
    answers = {q["id"]: q["options"][0] for q in questions}
    submit = client.post(
        f"/api/v1/aptitude/practice/{session_id}/submit",
        json={"answers": answers, "duration_seconds": 40},
        headers=headers,
    )
    assert submit.status_code == 200
    body = submit.json()
    assert body["xp_earned"] >= 10
    assert body["avg_seconds_per_question"] == 20.0
    assert len(body["breakdown"]) == 2

    # Duplicate submit blocked
    dup = client.post(
        f"/api/v1/aptitude/practice/{session_id}/submit",
        json={"answers": answers, "duration_seconds": 40},
        headers=headers,
    )
    assert dup.status_code == 409

    analytics = client.get("/api/v1/aptitude/analytics/my", headers=headers)
    assert analytics.status_code == 200
    assert analytics.json()["total_completed_sessions"] == 1
    assert analytics.json()["domains"][0]["domain"] == "numerical"
