from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.assessment_v34 import AssessmentScheduleWindow
from app.models.challenge import Challenge, ChallengeCategory, ChallengeDifficulty, ChallengeStatus
from app.models.user import User, UserRole


def test_challenge_lifecycle_transitions_eligibility_and_deadline_guards(client, db_session: Session):
    organizer = User(
        email="lc_org_pr12@questarena.dev",
        username="lc_org_pr12",
        full_name="LC Org",
        hashed_password="h",
        role=UserRole.ORG_ADMIN,
    )
    player = User(
        email="lc_player_pr12@questarena.dev",
        username="lc_player_pr12",
        full_name="LC Player",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([organizer, player])
    db_session.commit()
    db_session.refresh(organizer)
    db_session.refresh(player)

    draft_ch = Challenge(
        title="Draft Challenge",
        slug="draft-ch-pr12",
        description="Draft only",
        category=ChallengeCategory.QUIZ,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.DRAFT,
        xp_reward=50,
        max_attempts=2,
        creator_id=organizer.id,
        config={"questions": [{"prompt": "1+1?", "options": ["1", "2"], "correct_index": 1}]},
    )
    expired_ch = Challenge(
        title="Expired Challenge",
        slug="expired-ch-pr12",
        description="Past deadline",
        category=ChallengeCategory.QUIZ,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=50,
        creator_id=organizer.id,
    )
    db_session.add_all([draft_ch, expired_ch])
    db_session.commit()
    db_session.refresh(draft_ch)
    db_session.refresh(expired_ch)

    now = datetime.now(UTC)
    db_session.add(
        AssessmentScheduleWindow(
            challenge_id=expired_ch.id,
            opens_at=now - timedelta(hours=3),
            closes_at=now - timedelta(hours=1),
            allow_late_submission=False,
            created_by_id=organizer.id,
        )
    )
    db_session.commit()

    org_token = create_access_token(organizer.id, organizer.role.value)
    player_token = create_access_token(player.id, player.role.value)

    # Cannot register or submit to DRAFT challenge
    assert (
        client.post(
            f"/api/v1/challenges/{draft_ch.id}/register",
            headers={"Authorization": f"Bearer {player_token}"},
        ).status_code
        == 400
    )
    assert (
        client.post(
            f"/api/v1/challenges/{draft_ch.id}/submissions",
            json={"payload": {"answers": {"0": 1}}},
            headers={"Authorization": f"Bearer {player_token}"},
        ).status_code
        == 400
    )

    # Organizer transitions draft -> published -> archived; cannot unarchive as non-admin
    pub = client.post(
        f"/api/v1/challenges/{draft_ch.id}/transition?target_status=published",
        headers={"Authorization": f"Bearer {org_token}"},
    )
    assert pub.status_code == 200
    assert pub.json()["status"] == "published"

    elig = client.get(
        f"/api/v1/challenges/{draft_ch.id}/eligibility",
        headers={"Authorization": f"Bearer {player_token}"},
    )
    assert elig.status_code == 200
    assert elig.json()["eligible"] is True
    assert elig.json()["remaining_attempts"] == 2

    arch = client.post(
        f"/api/v1/challenges/{draft_ch.id}/transition?target_status=archived",
        headers={"Authorization": f"Bearer {org_token}"},
    )
    assert arch.status_code == 200
    assert (
        client.post(
            f"/api/v1/challenges/{draft_ch.id}/transition?target_status=published",
            headers={"Authorization": f"Bearer {org_token}"},
        ).status_code
        == 409
    )

    # Past deadline registration & submission blocked
    assert (
        client.post(
            f"/api/v1/challenges/{expired_ch.id}/register",
            headers={"Authorization": f"Bearer {player_token}"},
        ).status_code
        == 400
    )
    assert (
        client.post(
            f"/api/v1/challenges/{expired_ch.id}/submissions",
            json={"payload": {"answers": {}}},
            headers={"Authorization": f"Bearer {player_token}"},
        ).status_code
        == 403
    )
