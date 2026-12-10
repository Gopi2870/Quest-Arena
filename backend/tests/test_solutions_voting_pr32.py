from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.challenge import Challenge, ChallengeCategory, ChallengeDifficulty, ChallengeStatus
from app.models.user import User, UserRole


def test_solution_upvote_deduplication_filter_and_author_guards(client, db_session: Session):
    author = User(
        email="sol_auth_pr32@questarena.dev",
        username="sol_auth_pr32",
        full_name="Author",
        hashed_password="h",
        role=UserRole.ORG_ADMIN,
    )
    voter = User(
        email="sol_voter_pr32@questarena.dev",
        username="sol_voter_pr32",
        full_name="Voter",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([author, voter])
    db_session.commit()
    db_session.refresh(author)
    db_session.refresh(voter)

    ch = Challenge(
        title="PR32 Editorial Challenge",
        slug="pr32-editorial-ch",
        description="Binary search",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.MEDIUM,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=100,
        creator_id=author.id,
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)

    h_author = {"Authorization": f"Bearer {create_access_token(author.id, author.role.value)}"}
    h_voter = {"Authorization": f"Bearer {create_access_token(voter.id, voter.role.value)}"}

    sol = client.post(
        f"/api/v1/solutions/challenge/{ch.id}",
        json={
            "title": "O(log n) Binary Search",
            "language": "python",
            "code_or_notes": "def bs(a, x): ...",
            "complexity_notes": "O(log n)",
        },
        headers=h_author,
    )
    assert sol.status_code == 201
    sol_id = sol.json()["id"]

    # Upvote twice by same voter -> increments only once
    u1 = client.post(f"/api/v1/solutions/{sol_id}/upvote", headers=h_voter)
    assert u1.status_code == 200
    assert u1.json()["upvotes"] == 1

    u2 = client.post(f"/api/v1/solutions/{sol_id}/upvote", headers=h_voter)
    assert u2.status_code == 200
    assert u2.json()["upvotes"] == 1

    # Remove upvote -> drops back to 0
    unvote = client.delete(f"/api/v1/solutions/{sol_id}/upvote", headers=h_voter)
    assert unvote.status_code == 200
    assert unvote.json()["upvotes"] == 0

    # Language filter
    assert len(client.get(f"/api/v1/solutions/challenge/{ch.id}?language=python").json()) == 1
    assert len(client.get(f"/api/v1/solutions/challenge/{ch.id}?language=rust").json()) == 0

    # Non-author cannot patch or delete (403)
    assert client.patch(f"/api/v1/solutions/{sol_id}", json={"title": "Hijack"}, headers=h_voter).status_code == 403
    assert client.delete(f"/api/v1/solutions/{sol_id}", headers=h_voter).status_code == 403

    # Author can patch and delete
    assert client.patch(f"/api/v1/solutions/{sol_id}", json={"title": "Updated BS"}, headers=h_author).status_code == 200
    assert client.delete(f"/api/v1/solutions/{sol_id}", headers=h_author).status_code == 204
