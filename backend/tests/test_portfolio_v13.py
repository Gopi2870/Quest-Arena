from app.models.challenge import (
    Challenge,
    ChallengeCategory,
    ChallengeDifficulty,
    ChallengeStatus,
    Submission,
    SubmissionStatus,
)


def test_portfolio_visibility_github_skills_and_verified_history(client, db_session):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "port_v13@questarena.dev",
            "username": "portv13",
            "password": "Password123!",
            "full_name": "Portfolio V13",
        },
    )
    assert reg.status_code == 201
    user_id = reg.json()["user"]["id"]
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    # Add a passed challenge submission
    ch = Challenge(
        title="Portfolio Graph Challenge",
        slug="portfolio-graph-v13",
        description="Pass this to verify portfolio history.",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.MEDIUM,
        status=ChallengeStatus.PUBLISHED,
        creator_id=user_id,
    )
    db_session.add(ch)
    db_session.flush()
    db_session.add(
        Submission(
            challenge_id=ch.id,
            user_id=user_id,
            category=ChallengeCategory.CODING,
            status=SubmissionStatus.GRADED,
            score=100.0,
            passed=True,
            payload={"language": "python", "code": "print(1)"},
        )
    )
    db_session.commit()

    # Update portfolio settings (public with GitHub + skills)
    upd = client.put(
        "/api/v1/portfolio/settings",
        json={
            "is_public": True,
            "headline": "Full-Stack & Distributed Systems Engineer",
            "github_username": "@octocat",
            "website_url": "https://questarena.dev",
            "skills": ["Python", "FastAPI", "React", "PostgreSQL"],
        },
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["github_username"] == "octocat"

    pub = client.get("/api/v1/portfolio/public/portv13")
    assert pub.status_code == 200
    body = pub.json()
    assert body["github_url"] == "https://github.com/octocat"
    assert len(body["verified_challenges"]) == 1
    assert "Python" in body["skills"]

    # Switch portfolio to private -> anonymous viewer gets 403
    priv = client.put(
        "/api/v1/portfolio/settings",
        json={"is_public": False, "skills": ["Python"]},
        headers=headers,
    )
    assert priv.status_code == 200
    assert client.get("/api/v1/portfolio/public/portv13").status_code == 403
    # Owner can still view own portfolio
    assert client.get("/api/v1/portfolio/public/portv13", headers=headers).status_code == 200
