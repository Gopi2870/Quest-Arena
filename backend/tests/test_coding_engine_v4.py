from app.models.challenge import (
    Challenge,
    ChallengeCategory,
    ChallengeDifficulty,
    ChallengeStatus,
    Submission,
    SubmissionStatus,
)
from app.models.challenge_ext import ExecutionJobStatus, SubmissionExecutionJob
from app.services.coding_sandbox import evaluate_coding_submission


def test_hidden_test_cases_redacted_and_coding_engine_endpoints(client, db_session):
    score, passed, details = evaluate_coding_submission(
        {
            "test_cases": [
                {"input": "2", "expected_output": "4", "is_hidden": False},
                {"input": "5", "expected_output": "10", "is_hidden": True},
            ]
        },
        {"language": "python", "code": "n = int(input())\nprint(n * 2)"},
    )
    assert passed is True
    assert score == 100.0
    assert details["cases"][0]["expected"] == "4"
    assert details["cases"][1]["is_hidden"] is True
    assert details["cases"][1]["expected"] == "[hidden]"
    assert details["cases"][1]["actual"] == "[hidden]"

    langs = client.get("/api/v1/coding/languages")
    assert langs.status_code == 200
    assert any(lang["id"] == "python" and lang["judge0_id"] == 71 for lang in langs.json())

    health = client.get("/api/v1/coding/providers/health")
    assert health.status_code == 200
    assert "active_provider" in health.json()
    assert "queue_counts" in health.json()

    # Register user and create a failed job to verify /jobs/my and /retry
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "coder_v4@questarena.dev",
            "username": "coderv4",
            "password": "Password123!",
            "full_name": "Coder V4",
        },
    )
    assert reg.status_code == 201
    user_id = reg.json()["user"]["id"]
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    ch = Challenge(
        title="Double Number",
        slug="double-number-v4",
        description="Double the input.",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.PUBLISHED,
        config={"test_cases": [{"input": "3", "expected_output": "6", "is_hidden": False}]},
        creator_id=user_id,
    )
    db_session.add(ch)
    db_session.flush()

    sub = Submission(
        challenge_id=ch.id,
        user_id=user_id,
        category="coding",
        status=SubmissionStatus.FAILED,
        score=0.0,
        payload={"language": "python", "code": "print(int(input()) * 2)"},
    )
    db_session.add(sub)
    db_session.flush()

    job = SubmissionExecutionJob(
        submission_id=sub.id,
        provider="local",
        language="python",
        idempotency_key="retry-job-v4-1",
        status=ExecutionJobStatus.FAILED,
        runtime_ms=10,
        memory_kb=1024,
        retry_count=0,
        diagnostics={"reason": "transient"},
    )
    db_session.add(job)
    db_session.commit()

    jobs = client.get("/api/v1/coding/jobs/my", headers=headers)
    assert jobs.status_code == 200
    assert len(jobs.json()) == 1

    retried = client.post(f"/api/v1/coding/jobs/{job.id}/retry", headers=headers)
    assert retried.status_code == 200
    assert retried.json()["passed"] is True
    assert retried.json()["retry_count"] == 1
    assert retried.json()["score"] == 100.0
