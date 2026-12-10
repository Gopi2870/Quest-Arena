from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.aptitude import AptitudePracticeSession
from app.models.user import User, UserRole


def test_aptitude_section_analytics_speed_and_recommendations(client, db_session: Session):
    user = User(
        email="apt_pr15@questarena.dev",
        username="apt_pr15",
        full_name="Aptitude PR15",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    db_session.add_all(
        [
            AptitudePracticeSession(
                user_id=user.id,
                domain="numerical",
                difficulty="medium",
                questions_snapshot=[{"id": "1"}, {"id": "2"}],
                accuracy_percent=40.0,
                duration_seconds=120,
                status="completed",
                completed_at=datetime.now(UTC),
            ),
            AptitudePracticeSession(
                user_id=user.id,
                domain="logical",
                difficulty="medium",
                questions_snapshot=[{"id": "1"}, {"id": "2"}],
                accuracy_percent=95.0,
                duration_seconds=30,
                status="completed",
                completed_at=datetime.now(UTC),
            ),
        ]
    )
    db_session.commit()

    token = create_access_token(user.id, user.role.value)
    an = client.get("/api/v1/aptitude/analytics/my", headers={"Authorization": f"Bearer {token}"})
    assert an.status_code == 200
    body = an.json()
    assert body["weakest_domain"] == "numerical"
    assert body["strongest_domain"] == "logical"
    num_row = next(d for d in body["domains"] if d["domain"] == "numerical")
    assert num_row["avg_seconds_per_question"] == 60.0
    assert num_row["speed_rating"] == "needs_pacing"

    recs = client.get("/api/v1/aptitude/recommendations/my", headers={"Authorization": f"Bearer {token}"})
    assert recs.status_code == 200
    assert recs.json()["weakest_domain"] == "numerical"
    assert recs.json()["recommendations"][0]["priority"] == "high"
