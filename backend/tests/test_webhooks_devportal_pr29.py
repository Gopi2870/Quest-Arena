def _reg(client, email: str, username: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_webhook_url_validation_secret_rotation_toggle_and_retry(client):
    h_owner = _reg(client, "wh_owner@questarena.dev", "wh_owner")
    h_other = _reg(client, "wh_other@questarena.dev", "wh_other")

    # Reject non-http(s) URL
    bad_url = client.post(
        "/api/v1/webhooks",
        json={"url": "file:///etc/passwd", "events": ["xp.awarded"]},
        headers=h_owner,
    )
    assert bad_url.status_code == 400

    created = client.post(
        "/api/v1/webhooks",
        json={"url": "https://example.com/hooks/questarena", "events": ["xp.awarded"]},
        headers=h_owner,
    )
    assert created.status_code == 201
    wh_id = created.json()["id"]
    orig_secret = created.json()["secret"]

    # Non-owner gets 404 on rotate/toggle
    assert client.post(f"/api/v1/webhooks/{wh_id}/rotate-secret", headers=h_other).status_code == 404
    assert client.post(f"/api/v1/webhooks/{wh_id}/toggle", headers=h_other).status_code == 404

    # Owner rotates secret -> new whsec_...
    rotated = client.post(f"/api/v1/webhooks/{wh_id}/rotate-secret", headers=h_owner)
    assert rotated.status_code == 200
    assert rotated.json()["secret"].startswith("whsec_")
    assert rotated.json()["secret"] != orig_secret

    # Toggle active -> False -> True
    t1 = client.post(f"/api/v1/webhooks/{wh_id}/toggle", headers=h_owner)
    assert t1.status_code == 200
    assert t1.json()["is_active"] is False

    # Test ping & retry delivery
    ping = client.post(f"/api/v1/webhooks/{wh_id}/test", headers=h_owner)
    assert ping.status_code == 200
    delivery_id = ping.json()["id"]

    retry = client.post(f"/api/v1/webhooks/{wh_id}/deliveries/{delivery_id}/retry", headers=h_owner)
    assert retry.status_code == 200
    assert retry.json()["id"] != delivery_id
    assert retry.json()["event_type"] == "webhook.ping"
