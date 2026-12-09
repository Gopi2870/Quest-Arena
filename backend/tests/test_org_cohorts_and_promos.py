import hashlib
import hmac

from app.core.config import get_settings
from app.core.security import create_access_token
from app.models.user import User, UserRole


def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return res.json()["user"]["id"], {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_org_cohorts_announcements_promo_codes_and_stripe_webhook(client, db_session):
    uid, owner_h = _reg(client, "coh@questarena.dev", "coh_owner")
    mid, mem_h = _reg(client, "cohm@questarena.dev", "coh_mem")

    org = client.post("/api/v1/organizations", json={"name": "Cohort Academy"}, headers=owner_h).json()
    client.post("/api/v1/organizations/join", json={"invite_code": org["invite_code"]}, headers=mem_h)

    cohort = client.post(
        f"/api/v1/organizations/{org['id']}/cohorts",
        json={"name": "Fall 2026 Batch", "description": "Backend cohort"},
        headers=owner_h,
    )
    assert cohort.status_code == 201
    cid = cohort.json()["id"]

    add_mem = client.post(
        f"/api/v1/organizations/{org['id']}/cohorts/{cid}/members",
        json={"user_id": mid},
        headers=owner_h,
    )
    assert add_mem.status_code == 201
    assert len(client.get(f"/api/v1/organizations/{org['id']}/cohorts", headers=mem_h).json()) == 1

    ann = client.post(
        f"/api/v1/organizations/{org['id']}/announcements",
        json={"title": "Welcome Cohort", "body": "Kickoff starts Monday!"},
        headers=owner_h,
    )
    assert ann.status_code == 201
    assert len(client.get(f"/api/v1/organizations/{org['id']}/announcements", headers=mem_h).json()) == 1

    # Admin creates promo code -> 50% off Pro ($19 -> $9.50 = 950 cents)
    user = db_session.get(User, uid)
    user.role = UserRole.ADMIN
    db_session.commit()
    admin_h = {"Authorization": f"Bearer {create_access_token(user.id, UserRole.ADMIN.value)}"}

    promo = client.post(
        "/api/v1/billing/promo-codes",
        json={"code": "HALF50", "discount_percent": 50, "max_uses": 10},
        headers=admin_h,
    )
    assert promo.status_code == 201

    checkout = client.post(
        "/api/v1/billing/checkout",
        json={"tier": "pro", "promo_code": "HALF50"},
        headers=mem_h,
    )
    assert checkout.status_code == 200
    invoices = client.get("/api/v1/billing/invoices", headers=mem_h).json()
    assert invoices[0]["amount_cents"] == 950

    # Stripe webhook HMAC check
    settings = get_settings()
    settings.STRIPE_WEBHOOK_SECRET = "whsec_test_secret"
    payload = b'{"type":"invoice.paid"}'
    sig = hmac.new(b"whsec_test_secret", payload, hashlib.sha256).hexdigest()

    bad = client.post("/api/v1/billing/webhook/stripe", content=payload, headers={"X-Stripe-Signature": "wrong"})
    assert bad.status_code == 401

    ok = client.post("/api/v1/billing/webhook/stripe", content=payload, headers={"X-Stripe-Signature": sig})
    assert ok.status_code == 200
    assert ok.json()["received"] is True
    settings.STRIPE_WEBHOOK_SECRET = ""
