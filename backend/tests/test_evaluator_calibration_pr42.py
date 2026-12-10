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


def test_evaluator_workload_and_calibration(client, db_session: Session):
    rev = User(
        email="ev_rev_pr42@questarena.dev",
        username="ev_rev_pr42",
        full_name="Reviewer PR42",
        hashed_password="h",
        role=UserRole.REVIEWER,
    )
    usr = User(
        email="ev_usr_pr42@questarena.dev",
        username="ev_usr_pr42",
        full_name="User PR42",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([rev, usr])
    db_session.commit()
    db_session.refresh(rev)
    db_session.refresh(usr)

    ch = Challenge(
        title="PR42 Design Review",
        slug="pr42-design-review",
        description="Design",
        category=ChallengeCategory.DESIGN,
        difficulty=ChallengeDifficulty.MEDIUM,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=100,
        creator_id=rev.id,
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)

    s1 = Submission(
        challenge_id=ch.id,
        user_id=usr.id,
        category=ChallengeCategory.DESIGN,
        payload={"url": "https://figma.com/1"},
        status=SubmissionStatus.GRADED,
        score=88.0,
        passed=True,
    )
    s2 = Submission(
        challenge_id=ch.id,
        user_id=usr.id,
        category=ChallengeCategory.DESIGN,
        payload={"url": "https://figma.com/2"},
        status=SubmissionStatus.PENDING,
    )
    db_session.add_all([s1, s2])
    db_session.commit()
    db_session.refresh(s1)
    db_session.refresh(s2)

    db_session.add(DesignReview(submission_id=s1.id, reviewer_id=rev.id, rubric_scores={"ux": 88}, total_score=88.0))
    db_session.add(DesignEvaluatorAssignment(submission_id=s2.id, evaluator_id=rev.id))
    db_session.commit()

    h_rev = {"Authorization": f"Bearer {create_access_token(rev.id, rev.role.value)}"}
    h_usr = {"Authorization": f"Bearer {create_access_token(usr.id, usr.role.value)}"}

    wl = client.get("/api/v1/evaluator/workload", headers=h_rev)
    assert wl.status_code == 200
    w = wl.json()
    assert w["completed_reviews"] == 1
    assert w["average_score_given"] == 88.0
    assert w["assigned_pending"] == 1
    assert w["global_pending_designs"] == 1

    # Participant blocked from calibration (403); reviewer allowed
    assert client.get("/api/v1/evaluator/calibration", headers=h_usr).status_code == 403
    cal = client.get("/api/v1/evaluator/calibration", headers=h_rev)
    assert cal.status_code == 200
    assert any(r["username"] == "ev_rev_pr42" and r["average_score"] == 88.0 for r in cal.json()["reviewers"])
