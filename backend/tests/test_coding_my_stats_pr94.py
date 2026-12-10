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
from app.models.challenge_ext import ExecutionJobStatus, SubmissionExecutionJob
from app.models.user import User, UserRole


def test_coding_my_stats_and_my_submissions(client: TestClient, db_session: Session):
    assert client.get("/api/v1/coding/my-stats").status_code == 401
    assert client.get("/api/v1/coding/my-submissions").status_code == 401

    u1 = User(
        email="cod1_pr94@questarena.dev",
        username="cod1_pr94",
        full_name="Coder One",
        hashed_password="h",
        role=UserRole.USER,
    )
    u2 = User(
        email="cod2_pr94@questarena.dev",
        username="cod2_pr94",
        full_name="Coder Two",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    ch = Challenge(
        title="PR94 Coding Arena",
        slug="pr94-coding-arena",
        description="Test",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.MEDIUM,
        status=ChallengeStatus.PUBLISHED,
        creator_id=u1.id,
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)

    s1 = Submission(
        challenge_id=ch.id,
        user_id=u1.id,
        category=ChallengeCategory.CODING,
        score=100.0,
        max_score=100.0,
        passed=True,
        status=SubmissionStatus.GRADED,
    )
    s2 = Submission(
        challenge_id=ch.id,
        user_id=u1.id,
        category=ChallengeCategory.CODING,
        score=25.0,
        max_score=100.0,
        passed=False,
        status=SubmissionStatus.GRADED,
    )
    s_other = Submission(
        challenge_id=ch.id,
        user_id=u2.id,
        category=ChallengeCategory.CODING,
        score=90.0,
        max_score=100.0,
        passed=True,
        status=SubmissionStatus.GRADED,
    )
    db_session.add_all([s1, s2, s_other])
    db_session.commit()
    db_session.refresh(s1)
    db_session.refresh(s2)

    db_session.add_all([
        SubmissionExecutionJob(
            submission_id=s1.id,
            provider="local",
            language="python",
            idempotency_key="pr94-job-1",
            status=ExecutionJobStatus.COMPLETED,
            runtime_ms=20,
            memory_kb=1024,
        ),
        SubmissionExecutionJob(
            submission_id=s2.id,
            provider="local",
            language="cpp",
            idempotency_key="pr94-job-2",
            status=ExecutionJobStatus.COMPLETED,
            runtime_ms=40,
            memory_kb=2048,
        ),
    ])
    db_session.commit()

    h1 = {"Authorization": f"Bearer {create_access_token(str(u1.id), role=u1.role.value)}"}
    stats = client.get("/api/v1/coding/my-stats", headers=h1)
    assert stats.status_code == 200
    assert stats.json() == {
        "total_submissions": 2,
        "passed_submissions": 1,
        "pass_rate": 50.0,
        "average_runtime_ms": 30.0,
        "by_language": {"python": 1, "cpp": 1},
    }

    py_subs = client.get("/api/v1/coding/my-submissions?language=python", headers=h1)
    assert py_subs.status_code == 200
    rows = py_subs.json()
    assert len(rows) == 1
    assert rows[0]["submission_id"] == s1.id
    assert rows[0]["language"] == "python"
