from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.user import User, UserRole
from app.services.bi_v38 import (
    compute_organization_comparisons,
    compute_subscription_revenue_report,
    compute_user_skill_progression,
)

router = APIRouter(prefix="/analytics/v3", tags=["Business Intelligence"])


@router.get("/revenue")
def get_revenue_intelligence(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    return compute_subscription_revenue_report(db)


@router.get("/organizations/comparison")
def get_organization_comparisons(
    limit: int = Query(default=25, ge=1, le=100),
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    return {"organizations": compute_organization_comparisons(db, limit=limit)}


@router.get("/skill-progression/my")
def get_my_skill_progression(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return compute_user_skill_progression(db, current_user.id)
