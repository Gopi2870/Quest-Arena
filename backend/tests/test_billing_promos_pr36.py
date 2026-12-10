from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_promo_validation_deactivation_discounted_checkout_and_invoice_csv(client, db_session: Session):
    admin = User(
        email="bill_admin_pr36@questarena.dev",
        username="bill_admin_pr36",
        full_name="Bill Admin",
        hashed_password="h",
        role=UserRole.ADMIN,
    )
    buyer = User(
        email="bill_buyer_pr36@questarena.dev",
        username="bill_buyer_pr36",
        full_name="Bill Buyer",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([admin, buyer])
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(buyer)

    h_admin = {"Authorization": f"Bearer {create_access_token(admin.id, admin.role.value)}"}
    h_buyer = {"Authorization": f"Bearer {create_access_token(buyer.id, buyer.role.value)}"}

    # Admin creates promo code QUEST50 (50% off, max_uses=1)
    promo = client.post(
        "/api/v1/billing/promo-codes",
        json={"code": "QUEST50", "discount_percent": 50, "max_uses": 1},
        headers=h_admin,
    )
    assert promo.status_code == 201
    promo_id = promo.json()["id"]

    # Non-admin cannot list or deactivate promo codes (403)
    assert client.get("/api/v1/billing/promo-codes", headers=h_buyer).status_code == 403
    assert client.post(f"/api/v1/billing/promo-codes/{promo_id}/deactivate", headers=h_buyer).status_code == 403

    # Buyer validates promo -> 1900 * 0.5 = 950 cents
    val = client.post(
        "/api/v1/billing/promo-codes/validate",
        json={"code": "quest50", "tier": "pro"},
        headers=h_buyer,
    )
    assert val.status_code == 200
    assert val.json()["discounted_cents"] == 950

    # Buyer checks out with promo -> consumes max_uses=1
    co = client.post(
        "/api/v1/billing/checkout",
        json={"tier": "pro", "promo_code": "QUEST50"},
        headers=h_buyer,
    )
    assert co.status_code == 200

    # Second validation fails because max_uses=1 exhausted
    assert (
        client.post(
            "/api/v1/billing/promo-codes/validate",
            json={"code": "QUEST50", "tier": "pro"},
            headers=h_buyer,
        ).status_code
        == 400
    )

    # Admin deactivates promo
    deact = client.post(f"/api/v1/billing/promo-codes/{promo_id}/deactivate", headers=h_admin)
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False

    # Invoice CSV export includes discounted 950 cent invoice
    csv_res = client.get("/api/v1/billing/invoices/export", headers=h_buyer)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "950" in csv_res.text
