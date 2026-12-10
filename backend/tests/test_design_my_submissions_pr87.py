from fastapi.testclient import TestClient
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
from app.models.design_v2 import DesignRevisionRequest, DesignSubmissionAsset
from app.models.user import User, UserRole


def test_design_my_submissions_and_summary(client: TestClient, db_session: Session):
    assert client.get("/api/v1/designs/submissions/my").status_code == 401
    assert client.get("/api/v1/designs/submissions/my/summary").status_code == 401

    author = User(
        email="des_pr87@questarena.dev",
        username="des_pr87",
        full_name="Design PR87",
        hashed_password="h",
        role=UserRole.USER,
    )
    reviewer = User(
        email="rev_pr87@questarena.dev",
        username="rev_pr87",
        full_name="Reviewer PR87",
        hashed_password="h",
        role=UserRole.REVIEWER,
    )
    db_session.add_all([author, reviewer])
    db_session.commit()
    db_session.refresh(author)
    db_session.refresh(reviewer)

    ch = Challenge(
        title="PR87 UI Challenge",
        slug="pr87-ui-challenge",
        description="Design test",
        category=ChallengeCategory.DESIGN,
        difficulty=ChallengeDifficulty.MEDIUM,
        status=ChallengeStatus.PUBLISHED,
        creator_id=reviewer.id,
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)

    sub1 = Submission(
        challenge_id=ch.id,
        user_id=author.id,
        category=ChallengeCategory.DESIGN,
        score=0.0,
        max_score=100.0,
        passed=False,
        status=SubmissionStatus.PENDING,
    )
    sub2 = Submission(
        challenge_id=ch.id,
        user_id=author.id,
        category=ChallengeCategory.DESIGN,
        score=92.0,
        max_score=100.0,
        passed=True,
        status=SubmissionStatus.REVIEWED,
    )
    db_session.add_all([sub1, sub2])
    db_session.commit()
    db_session.refresh(sub1)

    db_session.add_all([
        DesignSubmissionAsset(
            submission_id=sub1.id,
            version_number=1,
            file_name="mock.png",
            mime_type="image/png",
            file_size_bytes=2048,
            asset_url="https://example.com/mock.png",
        ),
        DesignRevisionRequest(
            submission_id=sub1.id,
            reviewer_id=reviewer.id,
            reason="Improve contrast",
            checklist=["WCAG AA"],
            resolved=False,
        ),
    ])
    db_session.commit()

    h_auth = {"Authorization": f"Bearer {create_access_token(str(author.id), role=author.role.value)}"}
    subs = client.get("/api/v1/designs/submissions/my", headers=h_auth)
    assert subs.status_code == 200
    rows = {r["submission_id"]: r for r in subs.json()}
    assert len(rows) == 2
    assert rows[sub1.id]["assets_count"] == 1
    assert rows[sub1.id]["open_revisions_count"] == 1

    summary = client.get("/api/v1/designs/submissions/my/summary", headers=h_auth)
    assert summary.status_code == 200
    assert summary.json() == {
        "total_submissions": 2,
        "reviewed_count": 1,
        "pending_count": 1,
        "average_score": 92.0,
        "open_revisions_count": 1,
    }
