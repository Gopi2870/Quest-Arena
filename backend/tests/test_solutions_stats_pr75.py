from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.challenge import Challenge, ChallengeCategory, ChallengeDifficulty, ChallengeStatus
from app.models.solution import SharedSolution
from app.models.user import User, UserRole


def test_solutions_my_stats_and_top(client: TestClient, db_session: Session):
    assert client.get("/api/v1/solutions/my").status_code == 401
    assert client.get("/api/v1/solutions/my/stats").status_code == 401

    u1 = User(
        email="sol1_pr75@questarena.dev",
        username="sol1_pr75",
        full_name="Sol One",
        hashed_password="h",
        role=UserRole.USER,
    )
    u2 = User(
        email="sol2_pr75@questarena.dev",
        username="sol2_pr75",
        full_name="Sol Two",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    ch = Challenge(
        title="PR75 Editorial Challenge",
        slug="pr75-editorial-challenge",
        description="Test",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.MEDIUM,
        status=ChallengeStatus.PUBLISHED,
        creator_id=u1.id,
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)

    db_session.add_all([
        SharedSolution(
            challenge_id=ch.id,
            author_id=u1.id,
            title="Py Sol",
            language="python",
            code_or_notes="print(1)",
            upvotes=3,
        ),
        SharedSolution(
            challenge_id=ch.id,
            author_id=u1.id,
            title="Rust Sol",
            language="rust",
            code_or_notes="fn main() {}",
            upvotes=1,
        ),
        SharedSolution(
            challenge_id=ch.id,
            author_id=u2.id,
            title="Top Py Sol",
            language="python",
            code_or_notes="print(2)",
            upvotes=5,
        ),
    ])
    db_session.commit()

    h1 = {"Authorization": f"Bearer {create_access_token(str(u1.id), role=u1.role.value)}"}
    my_sols = client.get("/api/v1/solutions/my", headers=h1)
    assert my_sols.status_code == 200
    assert len(my_sols.json()) == 2

    my_stats = client.get("/api/v1/solutions/my/stats", headers=h1)
    assert my_stats.status_code == 200
    assert my_stats.json() == {
        "total_published": 2,
        "total_upvotes_received": 4,
        "languages_used": ["python", "rust"],
    }

    top_all = client.get("/api/v1/solutions/top")
    assert top_all.status_code == 200
    assert [s["title"] for s in top_all.json()[:3]] == ["Top Py Sol", "Py Sol", "Rust Sol"]

    top_rust = client.get("/api/v1/solutions/top?language=rust").json()
    assert len(top_rust) == 1
    assert top_rust[0]["title"] == "Rust Sol"
