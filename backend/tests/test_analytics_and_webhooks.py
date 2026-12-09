from app.services.webhook_service import sign_payload


def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_user_analytics_csv_export_and_webhooks(client):
    h = _reg(client, "ana@questarena.dev", "ana_user")

    ch = client.post(
        "/api/v1/challenges",
        json={
            "title": "Analytics Coding Quest",
            "description": "Print 123 to stdout.",
            "category": "coding",
            "config": {"test_cases": [{"input": "", "expected_output": "123"}]},
        },
        headers=h,
    ).json()

    client.post(
        f"/api/v1/challenges/{ch['id']}/submissions",
        json={"payload": {"language": "python", "code": "print(123)"}},
        headers=h,
    )

    tl = client.get("/api/v1/analytics/user/timeline?days=30", headers=h)
    assert tl.status_code == 200
    assert len(tl.json()["series"]) == 1
    assert tl.json()["series"][0]["passed"] == 1

    mx = client.get("/api/v1/analytics/user/matrix", headers=h)
    assert mx.status_code == 200
    coding_row = next(r for r in mx.json()["categories"] if r["category"] == "coding")
    assert coding_row["pass_rate"] == 100.0

    csv_res = client.get("/api/v1/analytics/export/submissions.csv", headers=h)
    assert csv_res.status_code == 200
    assert "submission_id,challenge_id,category" in csv_res.text

    # Webhooks CRUD + dry-run HMAC test
    wh = client.post(
        "/api/v1/webhooks",
        json={"url": "https://example.com/hooks/questarena", "events": ["xp.awarded"]},
        headers=h,
    )
    assert wh.status_code == 201
    wh_id = wh.json()["id"]
    assert wh.json()["secret"].startswith("whsec_")

    ping = client.post(f"/api/v1/webhooks/{wh_id}/test", headers=h)
    assert ping.status_code == 200
    assert ping.json()["status_code"] == 200
    assert ping.json()["response_body"] == "dry-run-ok"

    deliveries = client.get(f"/api/v1/webhooks/{wh_id}/deliveries", headers=h)
    assert deliveries.status_code == 200
    assert len(deliveries.json()) == 1

    assert len(sign_payload("secret", b'{"test":1}')) == 64
    assert client.delete(f"/api/v1/webhooks/{wh_id}", headers=h).status_code == 204
