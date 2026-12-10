from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_rewards_referral_validation_and_my_referrals(client: TestClient, db_session: Session):
    assert client.get("/api/v1/rewards/referrals/my").status_code == 401
    assert client.get("/api/v1/rewards/referrals/validate/NOPE-999").status_code == 404

    u1 = User(
        email="rf1_pr93@questarena.dev",
        username="rf1_pr93",
        full_name="Ref One",
        hashed_password="h",
        role=UserRole.USER,
    )
    u2 = User(
        email="rf2_pr93@questarena.dev",
        username="rf2_pr93",
        full_name="Ref Two",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    h1 = {"Authorization": f"Bearer {create_access_token(str(u1.id), role=u1.role.value)}"}
    h2 = {"Authorization": f"Bearer {create_access_token(str(u2.id), role=u2.role.value)}"}

    code_resp = client.get("/api/v1/rewards/referral-code", headers=h1)
    assert code_resp.status_code == 200
    code = code_resp.json()["referral_code"]

    val_before = client.get(f"/api/v1/rewards/referrals/validate/{code}")
    assert val_before.status_code == 200
    assert val_before.json()["valid"] is True
    assert val_before.json()["already_redeemed"] is False

    redeem = client.post("/api/v1/rewards/redeem-referral", json={"referral_code": code}, headers=h2)
    assert redeem.status_code == 200

    val_after = client.get(f"/api/v1/rewards/referrals/validate/{code}")
    assert val_after.status_code == 200
    assert val_after.json()["valid"] is False
    assert val_after.json()["already_redeemed"] is True

    my_refs = client.get("/api/v1/rewards/referrals/my", headers=h1)
    assert my_refs.status_code == 200
    assert len(my_refs.json()) == 1
    assert my_refs.json()[0]["referral_code"] == code
    assert my_refs.json()[0]["redeemed"] is True
