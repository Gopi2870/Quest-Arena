from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.ai_ext import AIFeedbackRating
from app.models.ai_log import AIInteractionLog
from app.models.challenge import Challenge, ChallengeCategory, ChallengeDifficulty, ChallengeStatus
from app.models.user import User, UserRole


def test_ai_v33_quotas_prompts_and_feedback_summary(client, db_session: Session):
    admin = User(
        email="ai33_admin@questarena.dev",
        username="ai33_admin",
        full_name="AI33 Admin",
        hashed_password="h",
        role=UserRole.ADMIN,
    )
    user = User(
        email="ai33_user@questarena.dev",
        username="ai33_user",
        full_name="AI33 User",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([admin, user])
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(user)

    admin_token = create_access_token(admin.id, admin.role.value)
    user_token = create_access_token(user.id, user.role.value)

    # Admin sets user daily limit to 1
    upd = client.put(
        f"/api/v1/ai/v3/quota/{user.id}",
        json={"daily_limit": 1},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert upd.status_code == 200
    assert upd.json()["daily_limit"] == 1

    # First consume succeeds, second returns 403
    c1 = client.post("/api/v1/ai/v3/quota/consume", headers={"Authorization": f"Bearer {user_token}"})
    assert c1.status_code == 200
    assert c1.json()["remaining"] == 0

    c2 = client.post("/api/v1/ai/v3/quota/consume", headers={"Authorization": f"Bearer {user_token}"})
    assert c2.status_code == 403

    # Prompt versioning
    p1 = client.post(
        "/api/v1/ai/v3/prompts",
        json={"name": "mentor_system", "system_prompt": "Be concise."},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    p2 = client.post(
        "/api/v1/ai/v3/prompts",
        json={"name": "mentor_system", "system_prompt": "Be concise and cite complexity."},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert p1.status_code == 201
    assert p2.json()["version"] == p1.json()["version"] + 1

    # Feedback summary
    log = AIInteractionLog(
        user_id=user.id,
        action="mentor_chat",
        provider="heuristic-local",
        prompt_summary="Explain BFS",
        response_payload={"reply": "Use a queue"},
    )
    db_session.add(log)
    db_session.flush()
    db_session.add(AIFeedbackRating(interaction_id=log.id, user_id=user.id, rating=5, helpful=True))
    db_session.commit()

    fb = client.get("/api/v1/ai/v3/feedback/summary", headers={"Authorization": f"Bearer {admin_token}"})
    assert fb.status_code == 200
    assert fb.json()["average_rating"] == 5.0
    assert fb.json()["helpful_percent"] == 100.0


def test_assessments_v34_rubrics_and_schedule_windows(client, db_session: Session):
    org = User(
        email="org34@questarena.dev",
        username="org34",
        full_name="Organizer 34",
        hashed_password="h",
        role=UserRole.ORG_ADMIN,
    )
    db_session.add(org)
    db_session.commit()
    db_session.refresh(org)
    token = create_access_token(org.id, org.role.value)

    rubric = client.post(
        "/api/v1/assessments/v3/rubrics",
        json={
            "name": "UI/UX Sprint Rubric",
            "criteria": [
                {"key": "usability", "label": "Usability", "max_score": 10, "weight": 1.5},
                {"key": "visuals", "label": "Visual Hierarchy", "max_score": 10, "weight": 1.0},
            ],
            "is_default": True,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert rubric.status_code == 201
    assert len(rubric.json()["criteria"]) == 2

    ch = Challenge(
        title="Timed Design Sprint",
        slug="timed-design-v34",
        description="Scheduled challenge",
        category=ChallengeCategory.DESIGN,
        difficulty=ChallengeDifficulty.MEDIUM,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=100,
        creator_id=org.id,
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)

    now = datetime.now(UTC)
    sched = client.put(
        f"/api/v1/assessments/v3/challenges/{ch.id}/schedule",
        json={
            "opens_at": (now - timedelta(hours=1)).isoformat(),
            "closes_at": (now + timedelta(hours=2)).isoformat(),
            "max_duration_minutes": 90,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert sched.status_code == 200

    status_resp = client.get(f"/api/v1/assessments/v3/challenges/{ch.id}/schedule")
    assert status_resp.status_code == 200
    assert status_resp.json()["scheduled"] is True
    assert status_resp.json()["is_open"] is True
