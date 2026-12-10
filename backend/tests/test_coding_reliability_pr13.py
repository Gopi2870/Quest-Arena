from sqlalchemy.orm import Session

from app.api.v1.coding_engine import classify_execution_failure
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


def test_classify_execution_failure():
    assert classify_execution_failure({"passed": True}) == "passed"
    assert classify_execution_failure({"passed": False, "timed_out": True}) == "timeout"
    assert (
        classify_execution_failure({"passed": False, "cases": [{"stderr": "SyntaxError: invalid syntax"}]})
        == "compilation_error"
    )
    assert (
        classify_execution_failure({"passed": False, "cases": [{"stderr": "ZeroDivisionError: division by zero"}]})
        == "runtime_error"
    )
    assert classify_execution_failure({"passed": False, "cases": [{"stderr": ""}]}) == "wrong_answer"


def test_coding_job_detail_retry_cap_and_auth(client, db_session: Session):
    owner = User(
        email="code_owner_pr13@questarena.dev",
        username="code_owner_pr13",
        full_name="Code Owner",
        hashed_password="h",
        role=UserRole.USER,
    )
    other = User(
        email="code_other_pr13@questarena.dev",
        username="code_other_pr13",
        full_name="Other User",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([owner, other])
    db_session.commit()
    db_session.refresh(owner)
    db_session.refresh(other)

    ch = Challenge(
        title="Echo Int",
        slug="echo-int-pr13",
        description="Return input",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=100,
        creator_id=owner.id,
        config={"test_cases": [{"input": "5", "expected": "5"}]},
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)

    sub = Submission(
        challenge_id=ch.id,
        user_id=owner.id,
        category=ChallengeCategory.CODING,
        payload={"language": "python", "code": "print(input())"},
        status=SubmissionStatus.FAILED,
        score=0.0,
        passed=False,
    )
    db_session.add(sub)
    db_session.flush()

    job = SubmissionExecutionJob(
        submission_id=sub.id,
        provider="mock",
        language="python",
        idempotency_key="job-pr13-1",
        status=ExecutionJobStatus.FAILED,
        retry_count=0,
    )
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)

    owner_token = create_access_token(owner.id, owner.role.value)
    other_token = create_access_token(other.id, other.role.value)

    # Other user cannot inspect or retry
    assert (
        client.get(f"/api/v1/coding/jobs/{job.id}", headers={"Authorization": f"Bearer {other_token}"}).status_code
        == 403
    )

    detail = client.get(f"/api/v1/coding/jobs/{job.id}", headers={"Authorization": f"Bearer {owner_token}"})
    assert detail.status_code == 200
    assert detail.json()["id"] == job.id

    # Retry succeeds and increments retry_count
    retry = client.post(f"/api/v1/coding/jobs/{job.id}/retry", headers={"Authorization": f"Bearer {owner_token}"})
    assert retry.status_code == 200
    assert retry.json()["retry_count"] == 1

    # Cap at MAX_JOB_RETRIES=3
    job.status = ExecutionJobStatus.TIMED_OUT
    job.retry_count = 3
    db_session.commit()
    capped = client.post(f"/api/v1/coding/jobs/{job.id}/retry", headers={"Authorization": f"Bearer {owner_token}"})
    assert capped.status_code == 400
