from app.core.security import create_access_token
from app.models.user import User, UserRole


def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return res.json()["user"]["id"], {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_ml_skill_gaps_adaptive_difficulty_predictor_and_mentor(client, db_session):
    uid, h = _reg(client, "ml@questarena.dev", "ml_user")

    # Submit a passing coding challenge so skill gaps use real verified data
    ch = client.post(
        "/api/v1/challenges",
        json={
            "title": "ML Coding Test",
            "description": "Print hello.",
            "category": "coding",
            "config": {"test_cases": [{"input": "", "expected_output": "hello"}]},
        },
        headers=h,
    ).json()
    client.post(
        f"/api/v1/challenges/{ch['id']}/submissions",
        json={"payload": {"language": "python", "code": "print('hello')"}},
        headers=h,
    )

    gaps = client.get("/api/v1/ai/skill-gaps", headers=h)
    assert gaps.status_code == 200
    assert gaps.json()["strongest_category"] == "coding"
    assert gaps.json()["categories"]["coding"]["pass_rate_percent"] == 100.0

    adapt = client.get("/api/v1/ai/adaptive-difficulty", headers=h)
    assert adapt.status_code == 200
    assert adapt.json()["recommended_difficulty"] in ("hard", "expert")

    pred = client.get("/api/v1/ai/predict-performance?category=coding&difficulty=medium", headers=h)
    assert pred.status_code == 200
    assert pred.json()["predicted_pass_probability"] > 50.0

    # Explain code & generate challenge draft
    exp = client.post("/api/v1/ai/explain-code", json={"code": "def f(x):\n    return x + 1\n"}, headers=h)
    assert exp.status_code == 200
    assert exp.json()["ast_metrics"]["functions"] == 1

    draft = client.post("/api/v1/ai/generate-challenge", json={"topic": "Graphs", "category": "coding"}, headers=h)
    assert draft.status_code == 200
    assert "Graphs" in draft.json()["title"]

    # Learning path
    lp = client.post(
        "/api/v1/ai/learning-paths",
        json={"goal": "Master Dynamic Programming", "target_category": "coding"},
        headers=h,
    )
    assert lp.status_code == 201
    assert len(lp.json()["steps"]) == 4

    # AI Mentor chat + history
    chat = client.post("/api/v1/ai/mentor/chat", json={"message": "What should I practice next?"}, headers=h)
    assert chat.status_code == 201
    assert len(client.get("/api/v1/ai/mentor/history", headers=h).json()) == 2

    # Prompt versioning (admin) + rating + monitoring
    user = db_session.get(User, uid)
    user.role = UserRole.ADMIN
    db_session.commit()
    admin_h = {"Authorization": f"Bearer {create_access_token(user.id, UserRole.ADMIN.value)}"}

    p1 = client.post("/api/v1/ai/prompts", json={"name": "mentor_v1", "system_prompt": "Be concise."}, headers=admin_h)
    p2 = client.post("/api/v1/ai/prompts", json={"name": "mentor_v1", "system_prompt": "Be thorough."}, headers=admin_h)
    assert p1.json()["version"] == 1
    assert p2.json()["version"] == 2

    hist = client.get("/api/v1/ai/history", headers=h).json()
    rate = client.post(
        "/api/v1/ai/ratings",
        json={"interaction_id": hist[0]["id"], "rating": 5, "helpful": True},
        headers=h,
    )
    assert rate.status_code == 201
    mon = client.get("/api/v1/ai/monitoring", headers=h).json()
    assert mon["total_ai_requests"] >= 2
    assert mon["average_rating"] == 5.0
