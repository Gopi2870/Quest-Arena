from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.responses import PaginationParams, paginate_query
from app.models.user import User


def test_request_id_and_security_headers_present(client):
    res = client.get("/health", headers={"X-Request-ID": "req-trace-123"})
    assert res.status_code == 200
    assert res.headers.get("X-Request-ID") == "req-trace-123"
    assert float(res.headers.get("X-Process-Time-Ms", "0")) >= 0
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert res.headers.get("Permissions-Policy") == "geolocation=(), microphone=(), camera=()"
    assert res.headers.get("X-XSS-Protection") == "1; mode=block"


def test_structured_error_format_and_auth_no_store(client):
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "not-an-email", "password": ""},
        headers={"X-Request-ID": "req-val-422"},
    )
    assert res.status_code == 422
    assert res.headers.get("Cache-Control") == "no-store"
    body = res.json()
    assert body["error"]["code"] == "REQUEST_VALIDATION_ERROR"
    assert body["error"]["request_id"] == "req-val-422"
    assert isinstance(body["error"]["details"], list)

    not_found = client.get("/api/v1/challenges/999999")
    assert not_found.status_code == 404
    nf_body = not_found.json()
    assert nf_body["error"]["code"] == "HTTP_404"
    assert "detail" in nf_body


def test_domain_exceptions_and_pagination_helper(db_session):
    err1 = NotFoundError("Challenge missing", details={"id": 42})
    assert err1.status_code == 404
    assert err1.error_code == "RESOURCE_NOT_FOUND"

    err2 = ConflictError("Duplicate slug")
    assert err2.status_code == 409

    err3 = ForbiddenError("Not allowed")
    assert err3.status_code == 403

    params = PaginationParams(page=1, page_size=5)
    assert params.offset == 0
    items, meta = paginate_query(db_session.query(User), params)
    assert isinstance(items, list)
    assert meta.page == 1
    assert meta.page_size == 5


def test_rewards_summary_after_checkin(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "rewards_summary@questarena.dev",
            "username": "rewardssummary",
            "password": "Password123!",
            "full_name": "Rewards Summary User",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["tokens"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    summary_before = client.get("/api/v1/rewards/summary", headers=headers)
    assert summary_before.status_code == 200
    assert summary_before.json()["checked_in_today"] is False
    assert summary_before.json()["total_checkins"] == 0

    checkin = client.post("/api/v1/rewards/daily-checkin", headers=headers)
    assert checkin.status_code == 200
    assert checkin.json()["already_checked_in"] is False

    summary_after = client.get("/api/v1/rewards/summary", headers=headers)
    assert summary_after.status_code == 200
    data = summary_after.json()
    assert data["checked_in_today"] is True
    assert data["total_checkins"] == 1
    assert data["next_checkin_xp"] >= 25
