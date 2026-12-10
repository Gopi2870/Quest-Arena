from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.assessment_v34 import AssessmentScheduleWindow
from app.models.challenge import Challenge, ChallengeCategory, ChallengeDifficulty, ChallengeStatus
from app.models.user import User, UserRole


def test_challenge_submission_blocked_outside_schedule_window(client, db_session: Session):
    creator = User(
        email="sched_org_pr03@questarena.dev",
        username="sched_org_pr03",
        full_name="Sched Org",
        hashed_password="h",
        role=UserRole.ORG_ADMIN,
    )
    player = User(
        email="sched_user_pr03@questarena.dev",
        username="sched_user_pr03",
        full_name="Sched User",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([creator, player])
    db_session.commit()
    db_session.refresh(creator)
    db_session.refresh(player)

    ch = Challenge(
        title="Closed Quiz",
        slug="closed-quiz-pr03",
        description="Expired window quiz",
        category=ChallengeCategory.QUIZ,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=50,
        creator_id=creator.id,
        config={"questions": [{"prompt": "1+1?", "options": ["1", "2"], "correct_index": 1}]},
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)

    now = datetime.now(UTC)
    db_session.add(
        AssessmentScheduleWindow(
            challenge_id=ch.id,
            opens_at=now - timedelta(hours=3),
            closes_at=now - timedelta(hours=1),
            allow_late_submission=False,
            created_by_id=creator.id,
        )
    )
    db_session.commit()

    token = create_access_token(player.id, player.role.value)
    resp = client.post(
        f"/api/v1/challenges/{ch.id}/submissions",
        json={"payload": {"answers": {"0": 1}}},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403
    assert "closed" in resp.json()["detail"].lower()
