import csv
import io

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models.user import User, UserRole
from app.services.analytics_v25 import (
    compute_category_accuracy,
    compute_challenge_conversion_funnel,
    compute_participant_retention,
    compute_xp_economy_report,
)

router = APIRouter(prefix="/analytics/v2", tags=["Analytics Intelligence"])


@router.get("/conversion-funnel")
def get_conversion_funnel(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return compute_challenge_conversion_funnel(db, limit=limit)


@router.get("/category-accuracy")
def get_category_accuracy(db: Session = Depends(get_db)):
    return {"categories": compute_category_accuracy(db)}


@router.get("/retention")
def get_participant_retention(
    _admin: User = Depends(require_roles(UserRole.ADMIN, UserRole.ORG_ADMIN)),
    db: Session = Depends(get_db),
):
    return compute_participant_retention(db)


@router.get("/xp-economy")
def get_xp_economy(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    return compute_xp_economy_report(db)


@router.get("/export/platform.csv")
def export_platform_analytics_csv(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    categories = compute_category_accuracy(db)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["category", "submissions", "passed", "pass_rate_percent", "average_score"])
    for row in categories:
        writer.writerow(
            [
                row["category"],
                row["submissions"],
                row["passed"],
                row["pass_rate_percent"],
                row["average_score"],
            ]
        )
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="questarena_category_analytics.csv"'},
    )
