from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.challenge import (
    Challenge,
    ChallengeCategory,
    ChallengeDifficulty,
    ChallengeStatus,
    Submission,
    SubmissionStatus,
)
from app.models.design_review import DesignReview
from app.models.user import User, UserRole


def test_design_versions_revision_resolution_and_rubric_summary(client, db_session: Session):
    designer = User(
        email="des_pr24@questarena.dev",
        username="des_pr24",
        full_name="Designer PR24",
        hashed_password="h",
        role=UserRole.USER,
    )
    reviewer = User(
        email="rev_pr24@questarena.dev",
        username="rev_pr24",
        full_name="Reviewer PR24",
        hashed_password="h",
        role=UserRole.REVIEWER,
    )
    db_session.add_all([designer, reviewer])
    db_session.commit()
    db_session.refresh(designer)
    db_session.refresh(reviewer)

    ch = Challenge(
        title="PR24 Design System",
        slug="pr24-design-system",
        description="Design tokens",
        category=ChallengeCategory.DESIGN,
        difficulty=ChallengeDifficulty.MEDIUM,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=120,
        creator_id=reviewer.id,
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)

    sub = Submission(
        challenge_id=ch.id,
        user_id=designer.id,
        category=ChallengeCategory.DESIGN,
        payload={"figma_url": "https://figma.com/file/pr24"},
        status=SubmissionStatus.GRADED,
        score=85.0,
        passed=True,
    )
    db_session.add(sub)
    db_session.commit()
    db_session.refresh(sub)

    des_h = {"Authorization": f"Bearer {create_access_token(designer.id, designer.role.value)}"}
    rev_h = {"Authorization": f"Bearer {create_access_token(reviewer.id, reviewer.role.value)}"}

    # Upload v1 and v2 assets
    a1 = client.post(
        f"/api/v1/designs/submissions/{sub.id}/assets",
        json={
            "file_name": "wireframe-v1.png",
            "mime_type": "image/png",
            "file_size_bytes": 10240,
            "asset_url": "https://cdn.questarena.dev/v1.png",
        },
        headers=des_h,
    )
    assert a1.status_code == 201
    a2 = client.post(
        f"/api/v1/designs/submissions/{sub.id}/assets",
        json={
            "file_name": "final-v2.pdf",
            "mime_type": "application/pdf",
            "file_size_bytes": 20480,
            "asset_url": "https://cdn.questarena.dev/v2.pdf",
        },
        headers=des_h,
    )
    assert a2.status_code == 201

    vers = client.get(f"/api/v1/designs/submissions/{sub.id}/versions")
    assert vers.status_code == 200
    assert vers.json()["version_count"] == 2
    assert vers.json()["latest_version"] == 2

    # Reviewer requests revision -> reviewer cannot resolve (403) -> designer resolves (200)
    rev_req = client.post(
        f"/api/v1/designs/submissions/{sub.id}/revision-request",
        json={"reason": "Increase contrast on primary buttons", "checklist": ["WCAG AA"]},
        headers=rev_h,
    )
    assert rev_req.status_code == 201
    rev_id = rev_req.json()["id"]

    bad_resolve = client.post(
        f"/api/v1/designs/submissions/{sub.id}/revision-request/{rev_id}/resolve",
        headers=rev_h,
    )
    assert bad_resolve.status_code == 403

    ok_resolve = client.post(
        f"/api/v1/designs/submissions/{sub.id}/revision-request/{rev_id}/resolve",
        headers=des_h,
    )
    assert ok_resolve.status_code == 200
    assert ok_resolve.json()["resolved"] is True

    # Rubric summary aggregation
    db_session.add_all(
        [
            DesignReview(
                submission_id=sub.id,
                reviewer_id=reviewer.id,
                rubric_scores={"clarity": 90, "hierarchy": 80},
                total_score=85.0,
                comments="Solid",
            ),
            DesignReview(
                submission_id=sub.id,
                reviewer_id=reviewer.id,
                rubric_scores={"clarity": 100, "hierarchy": 90},
                total_score=95.0,
                comments="Improved",
            ),
        ]
    )
    db_session.commit()

    summary = client.get(f"/api/v1/designs/submissions/{sub.id}/rubric-summary")
    assert summary.status_code == 200
    s = summary.json()
    assert s["review_count"] == 2
    assert s["average_total_score"] == 90.0
    assert s["criteria_averages"]["clarity"] == 95.0
    assert s["criteria_averages"]["hierarchy"] == 85.0
