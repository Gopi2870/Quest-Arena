import pytest
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.core.idempotency import check_or_store_idempotency
from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_idempotency_replay_and_payload_conflict(db_session: Session):
    u = User(
        email="idem_v31@questarena.dev",
        username="idem_v31",
        full_name="Idem User",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add(u)
    db_session.commit()
    db_session.refresh(u)

    replay1, cached1 = check_or_store_idempotency(
        db_session,
        key="req-abc-123",
        user_id=u.id,
        endpoint="/api/v1/billing/checkout",
        payload={"plan": "pro"},
        status_code=200,
        response_body={"subscription_id": 99},
    )
    assert replay1 is False
    assert cached1 is None

    replay2, cached2 = check_or_store_idempotency(
        db_session,
        key="req-abc-123",
        user_id=u.id,
        endpoint="/api/v1/billing/checkout",
        payload={"plan": "pro"},
    )
    assert replay2 is True
    assert cached2 == {"subscription_id": 99}

    with pytest.raises(ConflictError):
        check_or_store_idempotency(
            db_session,
            key="req-abc-123",
            user_id=u.id,
            endpoint="/api/v1/billing/checkout",
            payload={"plan": "enterprise"},
        )


def test_background_jobs_retry_and_dead_letter_queue(client, db_session: Session):
    admin = User(
        email="jobs_admin@questarena.dev",
        username="jobs_admin",
        full_name="Jobs Admin",
        hashed_password="h",
        role=UserRole.ADMIN,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    token = create_access_token(admin.id, admin.role.value)

    # Successful job
    ok_job = client.post(
        "/api/v1/jobs/enqueue",
        json={"job_type": "analytics.export", "payload": {"format": "csv"}, "max_attempts": 2},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert ok_job.status_code == 201
    ok_run = client.post(
        f"/api/v1/jobs/{ok_job.json()['id']}/run",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert ok_run.status_code == 200
    assert ok_run.json()["status"] == "succeeded"

    # Failing job -> retry_pending -> dead_letter
    fail_job = client.post(
        "/api/v1/jobs/enqueue",
        json={"job_type": "maintenance.echo", "payload": {"force_fail": True}, "max_attempts": 2},
        headers={"Authorization": f"Bearer {token}"},
    )
    jid = fail_job.json()["id"]
    run1 = client.post(f"/api/v1/jobs/{jid}/run", headers={"Authorization": f"Bearer {token}"})
    assert run1.json()["status"] == "retry_pending"
    assert run1.json()["attempts"] == 1

    run2 = client.post(f"/api/v1/jobs/{jid}/run", headers={"Authorization": f"Bearer {token}"})
    assert run2.json()["status"] == "dead_letter"
    assert run2.json()["attempts"] == 2

    dlq = client.get("/api/v1/jobs/admin/dead-letter", headers={"Authorization": f"Bearer {token}"})
    assert dlq.status_code == 200
    assert any(item["id"] == jid for item in dlq.json())
