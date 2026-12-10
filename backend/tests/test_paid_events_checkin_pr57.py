from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_paid_event_ticket_roster_my_tickets_and_idempotent_checkin(client, db_session: Session):
    org = User(
        email="pe_org_pr57@questarena.dev",
        username="pe_org_pr57",
        full_name="PE Org",
        hashed_password="h",
        role=UserRole.ORG_ADMIN,
    )
    buyer = User(
        email="pe_buy_pr57@questarena.dev",
        username="pe_buy_pr57",
        full_name="PE Buyer",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([org, buyer])
    db_session.commit()
    db_session.refresh(org)
    db_session.refresh(buyer)

    h_org = {"Authorization": f"Bearer {create_access_token(org.id, org.role.value)}"}
    h_buy = {"Authorization": f"Bearer {create_access_token(buyer.id, buyer.role.value)}"}

    assert client.post("/api/v1/billing/checkout", json={"tier": "enterprise"}, headers=h_org).status_code == 200

    ev = client.post(
        "/api/v1/billing/paid-events",
        json={"title": "PR57 Pro Summit", "ticket_price_cents": 2500, "capacity": 50},
        headers=h_org,
    )
    assert ev.status_code == 201
    ev_id = ev.json()["id"]

    t = client.post(
        f"/api/v1/billing/paid-events/{ev_id}/purchase",
        json={"idempotency_key": "pr57-t1"},
        headers=h_buy,
    )
    assert t.status_code == 201
    tid = t.json()["ticket_id"]

    my = client.get("/api/v1/billing/paid-events/my-tickets", headers=h_buy)
    assert my.status_code == 200
    assert len(my.json()) == 1

    # Buyer cannot view roster or check in (403)
    assert client.get(f"/api/v1/billing/paid-events/{ev_id}/tickets", headers=h_buy).status_code == 403
    assert (
        client.post(f"/api/v1/billing/paid-events/{ev_id}/tickets/{tid}/check-in", headers=h_buy).status_code == 403
    )

    # Organizer views roster and checks in idempotently
    roster = client.get(f"/api/v1/billing/paid-events/{ev_id}/tickets", headers=h_org)
    assert roster.status_code == 200
    assert len(roster.json()) == 1

    c1 = client.post(f"/api/v1/billing/paid-events/{ev_id}/tickets/{tid}/check-in", headers=h_org)
    assert c1.status_code == 200
    assert c1.json()["status"] == "checked_in"
    assert c1.json()["already_checked_in"] is False

    c2 = client.post(f"/api/v1/billing/paid-events/{ev_id}/tickets/{tid}/check-in", headers=h_org)
    assert c2.status_code == 200
    assert c2.json()["already_checked_in"] is True
