from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.user import User, UserRole
from app.models.webhook import WebhookDelivery


def test_webhooks_summary_and_endpoint_health(client: TestClient, db_session: Session):
    assert client.get("/api/v1/webhooks/summary").status_code == 401
    assert client.get("/api/v1/webhooks/1/health").status_code == 401

    u1 = User(
        email="wh1_pr76@questarena.dev",
        username="wh1_pr76",
        full_name="WH One",
        hashed_password="h",
        role=UserRole.USER,
    )
    u2 = User(
        email="wh2_pr76@questarena.dev",
        username="wh2_pr76",
        full_name="WH Two",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    h1 = {"Authorization": f"Bearer {create_access_token(str(u1.id), role=u1.role.value)}"}
    h2 = {"Authorization": f"Bearer {create_access_token(str(u2.id), role=u2.role.value)}"}

    empty_sum = client.get("/api/v1/webhooks/summary", headers=h1)
    assert empty_sum.status_code == 200
    assert empty_sum.json()["total_endpoints"] == 0

    ep = client.post(
        "/api/v1/webhooks",
        json={"url": "https://example.com/hook", "events": ["xp.awarded"]},
        headers=h1,
    )
    assert ep.status_code == 201
    ep_id = ep.json()["id"]

    assert client.post(f"/api/v1/webhooks/{ep_id}/test", headers=h1).status_code == 200

    db_session.add(
        WebhookDelivery(
            webhook_id=ep_id,
            event_type="xp.awarded",
            status_code=500,
            response_body="Internal Error",
        )
    )
    db_session.commit()

    summary = client.get("/api/v1/webhooks/summary", headers=h1)
    assert summary.status_code == 200
    assert summary.json() == {
        "total_endpoints": 1,
        "active_endpoints": 1,
        "total_deliveries": 2,
        "successful_deliveries": 1,
        "failed_deliveries": 1,
        "success_rate": 50.0,
    }

    health = client.get(f"/api/v1/webhooks/{ep_id}/health", headers=h1)
    assert health.status_code == 200
    h_data = health.json()
    assert h_data["webhook_id"] == ep_id
    assert h_data["total_deliveries"] == 2
    assert h_data["successful_deliveries"] == 1
    assert h_data["failed_deliveries"] == 1
    assert h_data["last_delivered_at"] is not None

    # Another user cannot inspect u1's webhook health
    assert client.get(f"/api/v1/webhooks/{ep_id}/health", headers=h2).status_code == 404
