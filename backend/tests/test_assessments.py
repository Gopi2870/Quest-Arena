def _register(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_coding_sandbox_dry_run_and_graded_submission(client):
    headers = _register(client, "coder@questarena.dev", "coder1")

    # Dry-run with mock adapter
    mock_run = client.post(
        "/api/v1/assessments/coding/run",
        json={"language": "python", "code": "print('hi')", "stdin": "hello-mock", "provider": "mock"},
        headers=headers,
    )
    assert mock_run.status_code == 200
    assert mock_run.json()["provider"] == "mock"
    assert mock_run.json()["stdout"] == "hello-mock"

    # Dry-run with local Python sandbox
    local_run = client.post(
        "/api/v1/assessments/coding/run",
        json={"language": "python", "code": "print(int(input()) * 2)", "stdin": "21", "provider": "local"},
        headers=headers,
    )
    assert local_run.status_code == 200
    assert local_run.json()["stdout"].strip() == "42"

    # Create coding challenge with test cases
    ch = client.post(
        "/api/v1/challenges",
        json={
            "title": "Double Integer",
            "description": "Read an integer from stdin and print double its value.",
            "category": "coding",
            "config": {
                "test_cases": [
                    {"input": "5\n", "expected_output": "10"},
                    {"input": "12\n", "expected_output": "24"},
                ]
            },
        },
        headers=headers,
    ).json()

    sub = client.post(
        f"/api/v1/challenges/{ch['id']}/submissions",
        json={"payload": {"language": "python", "code": "print(int(input()) * 2)"}},
        headers=headers,
    )
    assert sub.status_code == 201
    data = sub.json()
    assert data["score"] == 100.0
    assert data["passed"] is True
    assert data["status"] == "graded"


def test_quiz_and_aptitude_auto_scoring_with_negative_marking(client):
    headers = _register(client, "quiz@questarena.dev", "quizzer")
    ch = client.post(
        "/api/v1/challenges",
        json={
            "title": "Quantitative Aptitude",
            "description": "Solve math and logic questions.",
            "category": "aptitude",
            "config": {
                "passing_score": 50,
                "questions": [
                    {
                        "id": "q1",
                        "type": "numeric",
                        "prompt": "What is 15 * 4?",
                        "correct_answer": "60",
                        "points": 10,
                        "negative_points": 2.5,
                    },
                    {
                        "id": "q2",
                        "type": "single",
                        "prompt": "Prime number?",
                        "options": ["4", "9", "11", "15"],
                        "correct_answer": "11",
                        "points": 10,
                        "negative_points": 2.5,
                    },
                ],
            },
        },
        headers=headers,
    ).json()

    # 1 right (+10), 1 wrong (-2.5) -> 7.5/20 = 37.5% -> fail
    sub_fail = client.post(
        f"/api/v1/challenges/{ch['id']}/submissions",
        json={"payload": {"answers": {"q1": "60", "q2": "9"}}},
        headers=headers,
    )
    assert sub_fail.status_code == 201
    assert sub_fail.json()["score"] == 37.5
    assert sub_fail.json()["passed"] is False

    # Both right -> 100% -> pass
    sub_pass = client.post(
        f"/api/v1/challenges/{ch['id']}/submissions",
        json={"payload": {"answers": {"q1": "60", "q2": "11"}}},
        headers=headers,
    )
    assert sub_pass.status_code == 201
    assert sub_pass.json()["score"] == 100.0
    assert sub_pass.json()["passed"] is True


def test_design_submission_and_rubric_review(client):
    creator_headers = _register(client, "dcreator@questarena.dev", "dcreator")
    designer_headers = _register(client, "designer@questarena.dev", "designer1")

    ch = client.post(
        "/api/v1/challenges",
        json={
            "title": "Fintech Mobile Onboarding",
            "description": "Design a clean 3-step onboarding flow.",
            "category": "design",
        },
        headers=creator_headers,
    ).json()

    sub = client.post(
        f"/api/v1/challenges/{ch['id']}/submissions",
        json={"payload": {"design_url": "https://figma.com/file/demo", "notes": "Dark mode first"}},
        headers=designer_headers,
    ).json()
    assert sub["status"] == "pending"

    # Designer cannot review as non-privileged user
    forb = client.post(
        f"/api/v1/assessments/design/{sub['id']}/reviews",
        json={"rubric_scores": {"usability": 9, "visuals": 8}, "comments": "Self review"},
        headers=designer_headers,
    )
    assert forb.status_code == 403

    # Creator reviews submission
    rev = client.post(
        f"/api/v1/assessments/design/{sub['id']}/reviews",
        json={"rubric_scores": {"usability": 9, "visuals": 8, "hierarchy": 10}, "comments": "Great contrast!"},
        headers=creator_headers,
    )
    assert rev.status_code == 201
    assert rev.json()["total_score"] == 90.0

    # Verify submission updated
    subs = client.get(f"/api/v1/challenges/{ch['id']}/submissions", headers=designer_headers).json()
    assert subs[0]["status"] == "reviewed"
    assert subs[0]["score"] == 90.0
    assert subs[0]["passed"] is True
