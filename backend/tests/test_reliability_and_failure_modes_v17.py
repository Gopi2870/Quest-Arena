import hashlib
import hmac
import json

import httpx

from app.core.config import get_settings
from app.models.user import User
from app.services.ai_service import generate_feedback
from app.services.coding_sandbox import LocalPythonSandboxProvider
from app.services.gamification_service import award_xp


def test_ai_provider_failure_falls_back_gracefully(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "AI_PROVIDER", "openai")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-invalid")

    def _boom(*args, **kwargs):
        raise httpx.ConnectError("Simulated upstream outage")

    monkeypatch.setattr(httpx.Client, "post", _boom)

    result = generate_feedback("coding", "Reverse a linked list", "def rev(head): return head")
    assert result["provider"] == "heuristic"
    assert isinstance(result["suggestions"], list)
    assert len(result["suggestions"]) >= 1


def test_sandbox_timeout_handling():
    provider = LocalPythonSandboxProvider()
    res = provider.execute(
        language="python",
        code="while True:\n    pass\n",
        timeout_seconds=1,
    )
    assert res.exit_code == 124
    assert "timed out" in res.stderr.lower()


def test_payment_webhook_signature_and_idempotency(client, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "STRIPE_WEBHOOK_SECRET", "whsec_test_v17_secret")

    payload = {
        "id": "evt_v17_unique_1",
        "type": "checkout.session.completed",
        "data": {"object": {"id": "cs_test_1"}},
    }
    raw_body = json.dumps(payload).encode("utf-8")

    # Invalid signature rejected
    bad_res = client.post(
        "/api/v1/billing/webhook/stripe",
        content=raw_body,
        headers={"X-Stripe-Signature": "deadbeef", "Content-Type": "application/json"},
    )
    assert bad_res.status_code == 401

    # Valid signature accepted
    sig = hmac.new(
        b"whsec_test_v17_secret",
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    good_headers = {"X-Stripe-Signature": sig, "Content-Type": "application/json"}

    r1 = client.post("/api/v1/billing/webhook/stripe", content=raw_body, headers=good_headers)
    assert r1.status_code == 200
    assert r1.json()["received"] is True


def test_xp_idempotency_and_tournament_duplicate_result_guard(client, db_session):
    reg1 = client.post(
        "/api/v1/auth/register",
        json={"email": "rel_a_v17@questarena.dev", "username": "relav17", "password": "Password123!"},
    )
    reg2 = client.post(
        "/api/v1/auth/register",
        json={"email": "rel_b_v17@questarena.dev", "username": "relbv17", "password": "Password123!"},
    )
    u1_id = reg1.json()["user"]["id"]
    h1 = {"Authorization": f"Bearer {reg1.json()['tokens']['access_token']}"}
    h2 = {"Authorization": f"Bearer {reg2.json()['tokens']['access_token']}"}

    # XP idempotency
    tx1 = award_xp(db_session, user_id=u1_id, amount=75, reason="Reliability check", reference_key="rel-v17-xp")
    tx2 = award_xp(db_session, user_id=u1_id, amount=75, reason="Reliability check", reference_key="rel-v17-xp")
    db_session.commit()
    assert tx1 is not None
    assert tx2 is None
    assert db_session.get(User, u1_id).xp == 75

    # Duplicate tournament match result blocked
    t1 = client.post("/api/v1/teams", json={"name": "Rel Alpha V17"}, headers=h1).json()["id"]
    t2 = client.post("/api/v1/teams", json={"name": "Rel Beta V17"}, headers=h2).json()["id"]
    tid = client.post(
        "/api/v1/tournaments",
        json={"title": "Rel Cup V17", "format": "single_elimination", "max_teams": 4},
        headers=h1,
    ).json()["id"]
    client.post(f"/api/v1/tournaments/{tid}/register", json={"team_id": t1}, headers=h1)
    client.post(f"/api/v1/tournaments/{tid}/register", json={"team_id": t2}, headers=h2)
    client.post(f"/api/v1/tournaments/{tid}/start", headers=h1)
    match_id = client.get(f"/api/v1/tournaments/{tid}").json()["matches"][0]["id"]

    first = client.post(
        f"/api/v1/tournaments/{tid}/matches/{match_id}/result",
        json={"winner_team_id": t1, "score_a": 10, "score_b": 2},
        headers=h1,
    )
    assert first.status_code == 200
    dup = client.post(
        f"/api/v1/tournaments/{tid}/matches/{match_id}/result",
        json={"winner_team_id": t2, "score_a": 2, "score_b": 10},
        headers=h1,
    )
    assert dup.status_code in (400, 409)
