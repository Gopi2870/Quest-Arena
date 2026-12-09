from app.models.challenge import (
    Challenge,
    ChallengeCategory,
    ChallengeDifficulty,
    ChallengeStatus,
    Submission,
    SubmissionStatus,
)
from app.models.organization import Organization, OrganizationMember, OrgMemberRole


def test_ai_code_review_org_intelligence_and_usage_analytics(client, db_session):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "ai_v7@questarena.dev",
            "username": "aiv7user",
            "password": "Password123!",
            "full_name": "AI V7 User",
        },
    )
    assert reg.status_code == 201
    user_id = reg.json()["user"]["id"]
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    org = Organization(name="AI Guild V7", slug="ai-guild-v7", invite_code="AIGUILDV7", owner_id=user_id)
    db_session.add(org)
    db_session.flush()
    db_session.add(OrganizationMember(organization_id=org.id, user_id=user_id, role=OrgMemberRole.OWNER))

    ch = Challenge(
        title="Recursion Lab",
        slug="recursion-lab-v7",
        description="Compute factorial.",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.PUBLISHED,
        creator_id=user_id,
    )
    db_session.add(ch)
    db_session.flush()

    sub = Submission(
        challenge_id=ch.id,
        user_id=user_id,
        category=ChallengeCategory.CODING,
        status=SubmissionStatus.GRADED,
        score=75.0,
        feedback="3/4 test cases passed",
        payload={"language": "python", "code": "def fact(n):\n    return 1 if n <= 1 else n * fact(n-1)\n"},
    )
    db_session.add(sub)
    db_session.commit()

    review = client.post(
        "/api/v1/ai/code-review",
        json={
            "code": "def fact(n):\n    return 1 if n <= 1 else n * fact(n-1)\n",
            "language": "python",
            "submission_id": sub.id,
        },
        headers=headers,
    )
    assert review.status_code == 200
    body = review.json()
    assert body["verified_execution"]["verified_score"] == 75.0
    assert body["metrics"]["functions"] == 1
    assert len(body["suggestions"]) >= 1

    org_intel = client.get(f"/api/v1/ai/organizations/{org.id}/intelligence", headers=headers)
    assert org_intel.status_code == 200
    assert org_intel.json()["total_submissions"] == 1
    assert org_intel.json()["average_score"] == 75.0
    assert "coding" in org_intel.json()["category_distribution"]

    usage = client.get("/api/v1/ai/usage/analytics", headers=headers)
    assert usage.status_code == 200
    assert usage.json()["total_requests"] >= 1
    assert usage.json()["by_action"]["code_review"] >= 1
