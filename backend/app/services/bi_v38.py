from collections import defaultdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.billing import Invoice, Subscription, SubscriptionStatus
from app.models.billing_v14 import PaidEventTicket
from app.models.challenge import Challenge, Submission
from app.models.gamification import XPTransaction
from app.models.organization import Organization, OrganizationMember
from app.models.user import User


def compute_subscription_revenue_report(db: Session) -> dict:
    """Aggregate subscription tier counts, invoice totals, and paid event ticket revenue."""
    subs = db.scalars(select(Subscription)).all()
    by_tier: dict[str, int] = defaultdict(int)
    active_count = 0
    for s in subs:
        tier_val = s.tier.value if hasattr(s.tier, "value") else str(s.tier)
        by_tier[tier_val] += 1
        if s.status == SubscriptionStatus.ACTIVE:
            active_count += 1

    invoice_cents = db.scalar(select(func.coalesce(func.sum(Invoice.amount_cents), 0))) or 0
    ticket_cents = db.scalar(select(func.coalesce(func.sum(PaidEventTicket.amount_paid_cents), 0))) or 0

    return {
        "total_subscriptions": len(subs),
        "active_subscriptions": active_count,
        "subscriptions_by_tier": dict(by_tier),
        "invoice_revenue_cents": int(invoice_cents),
        "ticket_revenue_cents": int(ticket_cents),
        "total_revenue_cents": int(invoice_cents) + int(ticket_cents),
    }


def compute_organization_comparisons(db: Session, limit: int = 25) -> list[dict]:
    """Compare organizations by membership size, cumulative member XP, and private challenges."""
    orgs = db.scalars(select(Organization).order_by(Organization.id.asc()).limit(limit)).all()
    rows = []
    for org in orgs:
        member_count = (
            db.scalar(
                select(func.count(OrganizationMember.id)).where(
                    OrganizationMember.organization_id == org.id
                )
            )
            or 0
        )
        total_member_xp = (
            db.scalar(
                select(func.coalesce(func.sum(User.xp), 0))
                .join(OrganizationMember, OrganizationMember.user_id == User.id)
                .where(OrganizationMember.organization_id == org.id)
            )
            or 0
        )
        private_challenges = (
            db.scalar(
                select(func.count(Challenge.id)).where(Challenge.organization_id == org.id)
            )
            or 0
        )
        rows.append(
            {
                "organization_id": org.id,
                "name": org.name,
                "is_verified": org.is_verified,
                "member_count": int(member_count),
                "total_member_xp": int(total_member_xp),
                "private_challenges": int(private_challenges),
            }
        )
    rows.sort(key=lambda r: r["total_member_xp"], reverse=True)
    return rows


def compute_user_skill_progression(db: Session, user_id: int) -> dict:
    """Compute a participant's longitudinal score and XP progression by month."""
    subs = db.scalars(
        select(Submission)
        .where(Submission.user_id == user_id)
        .order_by(Submission.submitted_at.asc())
    ).all()
    txs = db.scalars(
        select(XPTransaction)
        .where(XPTransaction.user_id == user_id)
        .order_by(XPTransaction.created_at.asc())
    ).all()

    monthly_scores: dict[str, list[float]] = defaultdict(list)
    for s in subs:
        key = s.submitted_at.strftime("%Y-%m")
        monthly_scores[key].append(float(s.score))

    monthly_xp: dict[str, int] = defaultdict(int)
    for t in txs:
        key = t.created_at.strftime("%Y-%m")
        monthly_xp[key] += int(t.amount)

    all_months = sorted(set(monthly_scores.keys()) | set(monthly_xp.keys()))
    timeline = []
    for month in all_months:
        scores = monthly_scores.get(month, [])
        avg_score = round(sum(scores) / len(scores), 2) if scores else 0.0
        timeline.append(
            {
                "month": month,
                "submissions": len(scores),
                "average_score": avg_score,
                "xp_earned": monthly_xp.get(month, 0),
            }
        )
    return {"user_id": user_id, "timeline": timeline}
