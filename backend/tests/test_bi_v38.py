from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.billing import Invoice, Subscription, SubscriptionStatus, SubscriptionTier
from app.models.billing_v14 import PaidEvent, PaidEventTicket
from app.models.challenge import ChallengeCategory, Submission, SubmissionStatus
from app.models.gamification import XPTransaction
from app.models.organization import Organization, OrganizationMember, OrgMemberRole
from app.models.user import User, UserRole


def test_bi_v38_revenue_org_comparison_and_skill_progression(client, db_session: Session):
    admin = User(
        email="bi_admin_38@questarena.dev",
        username="bi_admin_38",
        full_name="BI Admin",
        hashed_password="h",
        role=UserRole.ADMIN,
    )
    user = User(
        email="bi_user_38@questarena.dev",
        username="bi_user_38",
        full_name="BI User",
        hashed_password="h",
        role=UserRole.USER,
        xp=600,
    )
    db_session.add_all([admin, user])
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(user)

    db_session.add(
        Subscription(
            user_id=user.id,
            tier=SubscriptionTier.PRO,
            status=SubscriptionStatus.ACTIVE,
        )
    )
    db_session.add(
        Invoice(user_id=user.id, amount_cents=1900, currency="usd", tier=SubscriptionTier.PRO)
    )
    ev = PaidEvent(host_user_id=admin.id, title="Summit 2026", ticket_price_cents=1500)
    db_session.add(ev)
    db_session.flush()
    db_session.add(
        PaidEventTicket(
            event_id=ev.id,
            user_id=user.id,
            amount_paid_cents=1500,
            idempotency_key="bi38-ticket-1",
        )
    )

    org = Organization(name="BI Org", slug="bi-org-38", invite_code="BIORG38", owner_id=admin.id, is_verified=True)
    db_session.add(org)
    db_session.flush()
    db_session.add(OrganizationMember(organization_id=org.id, user_id=user.id, role=OrgMemberRole.MEMBER))

    db_session.add(
        Submission(
            challenge_id=1,
            user_id=user.id,
            category=ChallengeCategory.CODING,
            payload={"code": "x"},
            score=92.0,
            passed=True,
            status=SubmissionStatus.GRADED,
        )
    )
    db_session.add(
        XPTransaction(user_id=user.id, amount=200, reason="bi_test", reference_key="bi38-xp-1")
    )
    db_session.commit()

    admin_token = create_access_token(admin.id, admin.role.value)
    user_token = create_access_token(user.id, user.role.value)

    # Non-admin blocked from revenue & org comparison
    assert (
        client.get("/api/v1/analytics/v3/revenue", headers={"Authorization": f"Bearer {user_token}"}).status_code
        == 403
    )

    rev = client.get("/api/v1/analytics/v3/revenue", headers={"Authorization": f"Bearer {admin_token}"})
    assert rev.status_code == 200
    assert rev.json()["invoice_revenue_cents"] >= 1900
    assert rev.json()["ticket_revenue_cents"] >= 1500
    assert rev.json()["total_revenue_cents"] >= 3400

    comp = client.get(
        "/api/v1/analytics/v3/organizations/comparison",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert comp.status_code == 200
    assert any(o["name"] == "BI Org" and o["total_member_xp"] >= 600 for o in comp.json()["organizations"])

    prog = client.get(
        "/api/v1/analytics/v3/skill-progression/my",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert prog.status_code == 200
    assert len(prog.json()["timeline"]) >= 1
    assert prog.json()["timeline"][0]["xp_earned"] >= 200
