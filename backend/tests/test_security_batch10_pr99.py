from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.challenge import (
    Challenge,
    ChallengeCategory,
    ChallengeDifficulty,
    ChallengeStatus,
    Submission,
    SubmissionStatus,
)
from app.models.quiz_session_pr14 import QuizSession
from app.models.season import Season, SeasonStanding
from app.models.user import User, UserRole


def test_batch10_cross_user_isolation_boundaries(client: TestClient, db_session: Session):
    u1 = User(
        email="b10s1@questarena.dev",
        username="b10s1",
        full_name="B10 Sec 1",
        hashed_password="h",
        role=UserRole.USER,
    )
    u2 = User(
        email="b10s2@questarena.dev",
        username="b10s2",
        full_name="B10 Sec 2",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    h1 = {"Authorization": f"Bearer {create_access_token(str(u1.id), role=u1.role.value)}"}
    h2 = {"Authorization": f"Bearer {create_access_token(str(u2.id), role=u2.role.value)}"}

    # 1. Seasons isolation
    season = Season(name="B10 Sec Season", slug="b10-sec-season", xp_multiplier=1.0, is_active=True)
    db_session.add(season)
    db_session.commit()
    db_session.refresh(season)
    db_session.add(SeasonStanding(season_id=season.id, user_id=u1.id, season_xp=200, wins=2, rank_tier="Bronze"))
    db_session.commit()
    assert client.get("/api/v1/seasons/my-history", headers=h2).json() == []

    # 2. Referrals isolation
    assert client.get("/api/v1/rewards/referral-code", headers=h1).status_code == 200
    assert client.get("/api/v1/rewards/referrals/my", headers=h2).json() == []

    # 3. Coding & Quiz isolation
    ch_code = Challenge(
        title="B10 Code",
        slug="b10-code",
        description="Code",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.PUBLISHED,
        creator_id=u1.id,
    )
    ch_quiz = Challenge(
        title="B10 Quiz",
        slug="b10-quiz",
        description="Quiz",
        category=ChallengeCategory.QUIZ,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.PUBLISHED,
        creator_id=u1.id,
    )
    db_session.add_all([ch_code, ch_quiz])
    db_session.commit()
    db_session.refresh(ch_code)
    db_session.refresh(ch_quiz)

    db_session.add_all([
        Submission(
            challenge_id=ch_code.id,
            user_id=u1.id,
            category=ChallengeCategory.CODING,
            score=100.0,
            max_score=100.0,
            passed=True,
            status=SubmissionStatus.GRADED,
        ),
        QuizSession(
            challenge_id=ch_quiz.id,
            user_id=u1.id,
            status="submitted",
            score=80.0,
            passed=True,
            question_order=["1"],
            saved_answers={"1": "A"},
            expires_at=datetime.now(UTC) + timedelta(minutes=10),
        ),
    ])
    db_session.commit()

    assert client.get("/api/v1/coding/my-submissions", headers=h2).json() == []
    assert client.get("/api/v1/coding/my-stats", headers=h2).json()["total_submissions"] == 0
    assert client.get("/api/v1/quiz/sessions/my-stats", headers=h2).json()["total_sessions"] == 0

    # 4. Jobs isolation
    job = client.post("/api/v1/jobs/enqueue", json={"job_type": "audit_export"}, headers=h1).json()
    assert client.get("/api/v1/jobs/my", headers=h2).json() == []
    assert client.post(f"/api/v1/jobs/{job['id']}/cancel", headers=h2).status_code == 404
