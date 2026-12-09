from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.services.reporting_service import build_category_matrix, build_user_timeline, export_submissions_csv

router = APIRouter(prefix="/analytics", tags=["Analytics & Reporting"])


@router.get("/user/timeline")
def get_user_timeline(
    days: int = Query(default=30, ge=1, le=365),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"days": days, "series": build_user_timeline(db, current_user, days=days)}


@router.get("/user/matrix")
def get_user_category_matrix(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"categories": build_category_matrix(db, current_user)}


@router.get("/export/submissions.csv")
def download_submissions_csv(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    csv_text = export_submissions_csv(db, current_user)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="questarena_submissions.csv"'},
    )
