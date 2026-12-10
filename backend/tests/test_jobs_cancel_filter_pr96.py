from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_jobs_filter_and_cancel(client: TestClient, db_session: Session):
    assert client.post("/api/v1/jobs/1/cancel").status_code == 401

    u1 = User(
        email="job1_pr96@questarena.dev",
        username="job1_pr96",
        full_name="Job One",
        hashed_password="h",
        role=UserRole.USER,
    )
    u2 = User(
        email="job2_pr96@questarena.dev",
        username="job2_pr96",
        full_name="Job Two",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    h1 = {"Authorization": f"Bearer {create_access_token(str(u1.id), role=u1.role.value)}"}
    h2 = {"Authorization": f"Bearer {create_access_token(str(u2.id), role=u2.role.value)}"}

    j1 = client.post("/api/v1/jobs/enqueue", json={"job_type": "export_report"}, headers=h1)
    assert j1.status_code == 201
    j2 = client.post("/api/v1/jobs/enqueue", json={"job_type": "send_digest"}, headers=h1)
    assert j2.status_code == 201
    j2_id = j2.json()["id"]

    # Another user cannot cancel u1's job
    assert client.post(f"/api/v1/jobs/{j2_id}/cancel", headers=h2).status_code == 404

    cancel = client.post(f"/api/v1/jobs/{j2_id}/cancel", headers=h1)
    assert cancel.status_code == 200
    assert cancel.json()["status"] == "canceled"

    # Re-canceling fails with 400
    assert client.post(f"/api/v1/jobs/{j2_id}/cancel", headers=h1).status_code == 400

    canceled_list = client.get("/api/v1/jobs/my?status_filter=canceled", headers=h1).json()
    assert len(canceled_list) == 1
    assert canceled_list[0]["id"] == j2_id

    by_type = client.get("/api/v1/jobs/my?job_type=export_report", headers=h1).json()
    assert len(by_type) == 1
    assert by_type[0]["id"] == j1.json()["id"]
