from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.challenge import Challenge, ChallengeCategory, ChallengeDifficulty, ChallengeStatus
from app.models.user import User, UserRole


def test_challenge_bookmarks_filter_and_comment_thread_guards(client, db_session: Session):
    u1 = User(
        email="cm_u1_pr41@questarena.dev",
        username="cm_u1_pr41",
        full_name="U1",
        hashed_password="h",
        role=UserRole.USER,
    )
    u2 = User(
        email="cm_u2_pr41@questarena.dev",
        username="cm_u2_pr41",
        full_name="U2",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    ch1 = Challenge(
        title="PR41 Coding",
        slug="pr41-coding",
        description="Coding",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=50,
        creator_id=u1.id,
    )
    ch2 = Challenge(
        title="PR41 Quiz",
        slug="pr41-quiz",
        description="Quiz",
        category=ChallengeCategory.QUIZ,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=50,
        creator_id=u1.id,
    )
    db_session.add_all([ch1, ch2])
    db_session.commit()
    db_session.refresh(ch1)
    db_session.refresh(ch2)

    h1 = {"Authorization": f"Bearer {create_access_token(u1.id, u1.role.value)}"}
    h2 = {"Authorization": f"Bearer {create_access_token(u2.id, u2.role.value)}"}

    # Bookmarks + category filter
    assert client.post(f"/api/v1/challenges/{ch1.id}/bookmark", headers=h1).json()["bookmarked"] is True
    assert client.post(f"/api/v1/challenges/{ch2.id}/bookmark", headers=h1).json()["bookmarked"] is True
    assert len(client.get("/api/v1/challenges/bookmarks/my?category=coding", headers=h1).json()) == 1

    # Comment + cross-challenge parent_id guard
    c1 = client.post(f"/api/v1/challenges/{ch1.id}/comments", json={"body": "Great problem!"}, headers=h1)
    assert c1.status_code == 201
    cid = c1.json()["id"]

    assert (
        client.post(
            f"/api/v1/challenges/{ch2.id}/comments",
            json={"body": "Cross-challenge reply", "parent_id": cid},
            headers=h2,
        ).status_code
        == 404
    )

    # Non-author cannot edit/delete (403); author can edit & delete
    assert client.patch(f"/api/v1/challenges/comments/{cid}", json={"body": "Hijacked"}, headers=h2).status_code == 403
    assert client.delete(f"/api/v1/challenges/comments/{cid}", headers=h2).status_code == 403
    assert client.patch(f"/api/v1/challenges/comments/{cid}", json={"body": "Edited!"}, headers=h1).status_code == 200
    assert client.delete(f"/api/v1/challenges/comments/{cid}", headers=h1).status_code == 204
