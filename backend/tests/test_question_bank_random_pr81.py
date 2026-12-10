from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_question_bank_random_set_and_my_questions(client: TestClient, db_session: Session):
    assert client.get("/api/v1/question-bank/my").status_code == 401

    u1 = User(
        email="qb1_pr81@questarena.dev",
        username="qb1_pr81",
        full_name="QB One",
        hashed_password="h",
        role=UserRole.USER,
    )
    u2 = User(
        email="qb2_pr81@questarena.dev",
        username="qb2_pr81",
        full_name="QB Two",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    h1 = {"Authorization": f"Bearer {create_access_token(str(u1.id), role=u1.role.value)}"}
    h2 = {"Authorization": f"Bearer {create_access_token(str(u2.id), role=u2.role.value)}"}

    for idx, diff in enumerate(["easy", "easy", "hard"], start=1):
        res = client.post(
            "/api/v1/question-bank",
            json={
                "category": "quiz",
                "difficulty": diff,
                "topic": "algorithms",
                "prompt": f"Sample question {idx} about sorting?",
                "options": ["A", "B"],
                "correct_answer": "A",
            },
            headers=h1,
        )
        assert res.status_code == 201

    res2 = client.post(
        "/api/v1/question-bank",
        json={
            "category": "aptitude",
            "difficulty": "medium",
            "topic": "logic",
            "prompt": "Other user logic question?",
            "options": ["Yes", "No"],
            "correct_answer": "Yes",
        },
        headers=h2,
    )
    assert res2.status_code == 201

    rand_easy = client.get("/api/v1/question-bank/random-set?difficulty=easy&count=1")
    assert rand_easy.status_code == 200
    assert len(rand_easy.json()) == 1
    assert rand_easy.json()[0]["difficulty"] == "easy"

    my_q = client.get("/api/v1/question-bank/my", headers=h1)
    assert my_q.status_code == 200
    assert len(my_q.json()) == 3
    assert all(q["author_id"] == u1.id for q in my_q.json())
