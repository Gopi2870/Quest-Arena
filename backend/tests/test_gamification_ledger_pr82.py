from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.gamification import XPTransaction
from app.models.user import User, UserRole


def test_gamification_ledger_history_and_popular_rewards(client: TestClient, db_session: Session):
    assert client.get("/api/v1/gamification/ledger/history").status_code == 401

    user = User(
        email="gam_pr82@questarena.dev",
        username="gam_pr82",
        full_name="Gam PR82",
        hashed_password="h",
        role=UserRole.USER,
        xp=250,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    db_session.add(XPTransaction(user_id=user.id, amount=250, reason="Challenge Win", reference_key="pr82_win"))
    db_session.commit()

    headers = {"Authorization": f"Bearer {create_access_token(str(user.id), role=user.role.value)}"}

    # Ensure catalog defaults & redeem 100 XP item
    popular_init = client.get("/api/v1/gamification/rewards/popular")
    assert popular_init.status_code == 200
    ronin = next(r for r in popular_init.json() if r["code"] == "title-code-ronin")

    redeem = client.post(
        f"/api/v1/gamification/rewards/{ronin['id']}/redeem",
        json={"idempotency_key": "pr82-redeem-1"},
        headers=headers,
    )
    assert redeem.status_code == 201

    all_hist = client.get("/api/v1/gamification/ledger/history", headers=headers)
    assert all_hist.status_code == 200
    assert all_hist.json()["total"] == 2

    credits = client.get("/api/v1/gamification/ledger/history?direction=credit", headers=headers).json()
    assert credits["total"] == 1
    assert credits["items"][0]["amount"] == 250

    debits = client.get("/api/v1/gamification/ledger/history?direction=debit", headers=headers).json()
    assert debits["total"] == 1
    assert debits["items"][0]["amount"] == -100

    popular_after = client.get("/api/v1/gamification/rewards/popular").json()
    assert popular_after[0]["code"] == "title-code-ronin"
    assert popular_after[0]["redeemed_count"] == 1
