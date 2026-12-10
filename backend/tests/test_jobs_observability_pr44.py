from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.idempotency import BackgroundJob
from app.models.user import User, UserRole


def test_job_stats_dead_letter_replay_and_idempotency_cleanup(client, db_session: Session):
    admin = User(
        email="job_adm_pr44@questarena.dev",
        username="job_adm_pr44",
        full_name="Job Admin",
        hashed_password="h",
        role=UserRole.ADMIN,
    )
    user = User(
        email="job_usr_pr44@questarena.dev",
        username="job_usr_pr44",
        full_name="Job User",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([admin, user])
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(user)

    dlq = BackgroundJob(
        job_type="analytics_export",
        payload={},
        status="dead_letter",
        attempts=3,
        max_attempts=3,
        last_error="timeout",
        created_by_id=user.id,
    )
    done = BackgroundJob(
        job_type="noop",
        payload={},
        status="completed",
        attempts=1,
        max_attempts=3,
        created_by_id=user.id,
    )
    db_session.add_all([dlq, done])
    db_session.commit()
    db_session.refresh(dlq)
    db_session.refresh(done)

    h_admin = {"Authorization": f"Bearer {create_access_token(admin.id, admin.role.value)}"}
    h_user = {"Authorization": f"Bearer {create_access_token(user.id, user.role.value)}"}

    stats = client.get("/api/v1/jobs/stats", headers=h_user)
    assert stats.status_code == 200
    assert stats.json()["total"] == 2
    assert stats.json()["by_status"]["dead_letter"] == 1

    # Non-admin blocked (403); completed job blocked (400)
    assert client.post(f"/api/v1/jobs/admin/{dlq.id}/replay", headers=h_user).status_code == 403
    assert client.post(f"/api/v1/jobs/admin/{done.id}/replay", headers=h_admin).status_code == 400

    replayed = client.post(f"/api/v1/jobs/admin/{dlq.id}/replay", headers=h_admin)
    assert replayed.status_code == 200
    assert replayed.json()["status"] == "queued"
    assert replayed.json()["attempts"] == 0

    clean = client.post("/api/v1/jobs/admin/cleanup-idempotency?older_than_hours=24", headers=h_admin)
    assert clean.status_code == 200
    assert clean.json()["deleted"] == 0
