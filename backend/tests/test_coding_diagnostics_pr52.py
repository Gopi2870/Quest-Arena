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


def test_coding_submission_diagnostics_redacts_hidden_tests_and_enforces_auth(client, db_session: Session):
    owner = User(
        email="cd_own_pr52@questarena.dev",
        username="cd_own_pr52",
        full_name="Owner",
        hashed_password="h",
        role=UserRole.USER,
    )
    other = User(
        email="cd_oth_pr52@questarena.dev",
        username="cd_oth_pr52",
        full_name="Other",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([owner, other])
    db_session.commit()
    db_session.refresh(owner)
    db_session.refresh(other)

    ch = Challenge(
        title="PR52 Diagnostics",
        slug="pr52-diagnostics",
        description="Coding",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.MEDIUM,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=100,
        creator_id=owner.id,
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)

    sub = Submission(
        challenge_id=ch.id,
        user_id=owner.id,
        category=ChallengeCategory.CODING,
        payload={"language": "python", "code": "print(1)"},
        status=SubmissionStatus.GRADED,
        score=50.0,
        passed=False,
    )
    db_session.add(sub)
    db_session.commit()
    db_session.refresh(sub)

    db_session.add(
        SubmissionExecutionJob(
            submission_id=sub.id,
            provider="local",
            language="python",
            idempotency_key="pr52-diag-1",
            status=ExecutionJobStatus.COMPLETED,
            runtime_ms=12,
            memory_kb=1024,
            diagnostics={
                "passed": False,
                "cases": [
                    {"is_hidden": False, "input": "1", "expected": "1", "passed": True},
                    {"is_hidden": True, "input": "SECRET_INPUT", "expected": "SECRET_OUT", "passed": False},
                ],
            },
        )
    )
    db_session.commit()

    h_owner = {"Authorization": f"Bearer {create_access_token(owner.id, owner.role.value)}"}
    h_other = {"Authorization": f"Bearer {create_access_token(other.id, other.role.value)}"}

    assert client.get(f"/api/v1/coding/submissions/{sub.id}/diagnostics", headers=h_other).status_code == 403

    diag = client.get(f"/api/v1/coding/submissions/{sub.id}/diagnostics", headers=h_owner)
    assert diag.status_code == 200
    body = diag.json()
    assert body["job"]["failure_type"] == "wrong_answer"
    assert "SECRET_INPUT" not in str(body)
    assert body["job"]["cases"][1] == {"is_hidden": True, "passed": False}
