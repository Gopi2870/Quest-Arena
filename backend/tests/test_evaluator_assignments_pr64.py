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
from app.models.design_review import DesignReview
from app.models.design_v2 import DesignEvaluatorAssignment
from app.models.user import User, UserRole


def test_evaluator_my_assignments_and_my_reviews(client: TestClient, db_session: Session):
    assert client.get("/api/v1/evaluator/my-assignments").status_code == 401
    assert client.get("/api/v1/evaluator/my-reviews").status_code == 401

    reviewer = User(
        email="rev_pr64@questarena.dev",
        username="rev_pr64",
        full_name="Reviewer PR64",
        hashed_password="h",
        role=UserRole.REVIEWER,
    )
    author = User(
        email="auth_pr64@questarena.dev",
        username="auth_pr64",
        full_name="Author PR64",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([reviewer, author])
    db_session.commit()
    db_session.refresh(reviewer)
    db_session.refresh(author)

    ch = Challenge(
        title="PR64 Design System",
        slug="pr64-design-system",
        description="Design challenge",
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
        score=88.0,
        max_score=100.0,
        passed=True,
        status=SubmissionStatus.REVIEWED,
    )
    db_session.add_all([sub1, sub2])
    db_session.commit()
    db_session.refresh(sub1)
    db_session.refresh(sub2)

    db_session.add_all([
        DesignEvaluatorAssignment(submission_id=sub1.id, evaluator_id=reviewer.id, status="assigned"),
        DesignEvaluatorAssignment(submission_id=sub2.id, evaluator_id=reviewer.id, status="completed"),
        DesignReview(
            submission_id=sub2.id,
            reviewer_id=reviewer.id,
            rubric_scores={"clarity": 44, "craft": 44},
            total_score=88.0,
            comments="Strong typography and layout.",
        ),
    ])
    db_session.commit()

    h_rev = {"Authorization": f"Bearer {create_access_token(str(reviewer.id), role=reviewer.role.value)}"}
    all_assign = client.get("/api/v1/evaluator/my-assignments", headers=h_rev)
    assert all_assign.status_code == 200
    assert len(all_assign.json()) == 2

    only_assigned = client.get("/api/v1/evaluator/my-assignments?status_filter=assigned", headers=h_rev)
    assert only_assigned.status_code == 200
    assert len(only_assigned.json()) == 1
    assert only_assigned.json()[0]["submission_id"] == sub1.id

    my_reviews = client.get("/api/v1/evaluator/my-reviews", headers=h_rev)
    assert my_reviews.status_code == 200
    rev_rows = my_reviews.json()
    assert len(rev_rows) == 1
    assert rev_rows[0]["total_score"] == 88.0
    assert rev_rows[0]["comments"] == "Strong typography and layout."
