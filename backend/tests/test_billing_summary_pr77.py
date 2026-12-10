from fastapi.testclient import TestClient


def test_billing_summary_and_invoice_tier_filter(client: TestClient):
    assert client.get("/api/v1/billing/summary").status_code == 401

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "bill_pr77@example.com",
            "username": "bill_pr77",
            "password": "Password123!",
            "full_name": "Bill PR77",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    free_sum = client.get("/api/v1/billing/summary", headers=headers)
    assert free_sum.status_code == 200
    assert free_sum.json()["tier"] == "free"
    assert free_sum.json()["total_invoices"] == 0
    assert free_sum.json()["total_spent_cents"] == 0

    assert client.post("/api/v1/billing/checkout", json={"tier": "pro"}, headers=headers).status_code == 200
    assert client.post("/api/v1/billing/checkout", json={"tier": "enterprise"}, headers=headers).status_code == 200

    summary = client.get("/api/v1/billing/summary", headers=headers)
    assert summary.status_code == 200
    s = summary.json()
    assert s["tier"] == "enterprise"
    assert s["total_invoices"] == 2
    assert s["total_spent_cents"] == 11800

    pro_invoices = client.get("/api/v1/billing/invoices?tier=pro", headers=headers)
    assert pro_invoices.status_code == 200
    assert len(pro_invoices.json()) == 1
    assert pro_invoices.json()[0]["tier"] == "pro"
