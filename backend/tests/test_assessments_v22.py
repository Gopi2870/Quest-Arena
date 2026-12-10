from sqlalchemy.orm import Session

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
from app.services.plagiarism_service import compute_code_similarity
from app.services.sandbox_registry import scan_submission_safety


def test_sandbox_safety_and_code_similarity():
    safe, violations = scan_submission_safety("python", "import os\nos.system('rm -rf /')")
    assert safe is False
    assert "os.system(" in violations

    ok, clean_violations = scan_submission_safety("python", "def add(a, b):\n    return a + b\n")
    assert ok is True
    assert clean_violations == []

    sim_same = compute_code_similarity(
        "def solve(nums):\n    total = 0\n    for x in nums:\n        total += x\n    return total",
        "def solve(nums):\n    total = 0\n    for x in nums:\n        total += x\n    return total",
    )
    assert sim_same == 1.0

    sim_diff = compute_code_similarity(
        "def solve(nums): return sum(nums)",
        "class Graph:\n    def bfs(self, start):\n        queue = [start]\n        return queue",
    )
    assert sim_diff < 0.3


def test_assessments_v22_endpoints(client, db_session: Session):
    langs = client.get("/api/v1/assessments/v2/languages")
    assert langs.status_code == 200
    assert any(item["language"] == "python" for item in langs.json()["languages"])

    unsafe = client.post(
        "/api/v1/assessments/v2/safety-check",
        json={"language": "python", "source_code": "os.system('whoami')"},
    )
    assert unsafe.status_code == 200
    assert unsafe.json()["safe"] is False

    # Create two users + quiz/coding challenges for similarity, item analysis, and evaluator metrics
    u1 = User(
        email="assessor1@questarena.dev",
        username="assessor1",
        full_name="Assessor One",
        hashed_password="h",
        role=UserRole.ADMIN,
    )
    u2 = User(
        email="student2@questarena.dev",
        username="student2",
        full_name="Student Two",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    coding_ch = Challenge(
        title="Sum Array",
        slug="sum-array-v22",
        description="Sum elements",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=100,
        creator_id=u1.id,
    )
    quiz_ch = Challenge(
        title="CS Basics Quiz",
        slug="cs-basics-v22",
        description="Quiz",
        category=ChallengeCategory.QUIZ,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=80,
        creator_id=u1.id,
        config={
            "questions": [
                {"prompt": "2+2?", "options": ["3", "4"], "correct_index": 1},
                {"prompt": "Binary of 2?", "options": ["10", "11"], "correct_index": 0},
            ]
        },
    )
    db_session.add_all([coding_ch, quiz_ch])
    db_session.commit()
    db_session.refresh(coding_ch)
    db_session.refresh(quiz_ch)

    s1 = Submission(
        challenge_id=coding_ch.id,
        user_id=u1.id,
        category=ChallengeCategory.CODING,
        payload={"code": "def solve(nums):\n    total = 0\n    for n in nums:\n        total += n\n    return total"},
        status=SubmissionStatus.GRADED,
        score=100.0,
    )
    s2 = Submission(
        challenge_id=coding_ch.id,
        user_id=u2.id,
        category=ChallengeCategory.CODING,
        payload={"code": "def solve(nums):\n    total = 0\n    for n in nums:\n        total += n\n    return total"},
        status=SubmissionStatus.GRADED,
        score=100.0,
    )
    qs = Submission(
        challenge_id=quiz_ch.id,
        user_id=u2.id,
        category=ChallengeCategory.QUIZ,
        payload={"answers": {"0": 1, "1": 1}},
        status=SubmissionStatus.GRADED,
        score=50.0,
    )
    db_session.add_all([s1, s2, qs])
    db_session.commit()
    db_session.refresh(s1)

    review = DesignReview(
        submission_id=s1.id,
        reviewer_id=u1.id,
        rubric_scores={"usability": 9},
        total_score=90.0,
        comments="Clean",
    )
    db_session.add(review)
    db_session.commit()

    # Login as u1 (ADMIN) via JWT helper
    from app.core.security import create_access_token

    token = create_access_token(u1.id, u1.role.value)
    sim_resp = client.post(
        f"/api/v1/assessments/v2/submissions/{s1.id}/similarity",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert sim_resp.status_code == 200
    assert sim_resp.json()["flagged"] is True
    assert sim_resp.json()["max_similarity"] == 1.0

    item_resp = client.get(
        f"/api/v1/assessments/v2/quiz/{quiz_ch.id}/item-analysis",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert item_resp.status_code == 200
    items = item_resp.json()["items"]
    assert items[0]["accuracy_percent"] == 100.0
    assert items[1]["accuracy_percent"] == 0.0

    eval_resp = client.get(
        "/api/v1/assessments/v2/evaluators/performance",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert eval_resp.status_code == 200
    assert eval_resp.json()["evaluators"][0]["reviews_completed"] == 1
