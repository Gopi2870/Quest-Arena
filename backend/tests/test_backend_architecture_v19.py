import pytest
from sqlalchemy.orm import Session

from app.core.database import transactional
from app.core.events import ChallengeSubmittedEvent, EventBus
from app.core.exceptions import NotFoundError
from app.core.logging import MetricsCollector
from app.core.responses import PaginationParams, SortParams, paginate_list
from app.models.challenge import Challenge, ChallengeCategory, ChallengeDifficulty, ChallengeStatus
from app.models.organization import Organization
from app.models.user import User, UserRole
from app.repositories import (
    ChallengeRepository,
    OrganizationRepository,
    UserRepository,
)


def test_transactional_commit_and_rollback(db_session: Session):
    user = User(
        email="tx_user@questarena.dev",
        username="tx_user",
        full_name="TX User",
        hashed_password="hashed",
        role=UserRole.USER,
    )
    with transactional(db_session):
        db_session.add(user)

    repo = UserRepository(db_session)
    assert repo.get_by_email("tx_user@questarena.dev") is not None

    with pytest.raises(RuntimeError):
        with transactional(db_session):
            db_session.add(
                User(
                    email="tx_rollback@questarena.dev",
                    username="tx_rollback",
                    full_name="Rollback",
                    hashed_password="hashed",
                )
            )
            raise RuntimeError("force rollback")

    assert repo.get_by_email("tx_rollback@questarena.dev") is None


def test_repositories_and_sorting_pagination(db_session: Session):
    user_repo = UserRepository(db_session)
    u = user_repo.create(
        User(
            email="repo_owner@questarena.dev",
            username="repo_owner",
            full_name="Repo Owner",
            hashed_password="hashed",
            xp=250,
        )
    )
    assert user_repo.get_or_404(u.id).username == "repo_owner"
    with pytest.raises(NotFoundError):
        user_repo.get_or_404(999999)

    assert len(user_repo.search_active("repo_owner")) == 1

    ch_repo = ChallengeRepository(db_session)
    for idx in range(3):
        ch_repo.create(
            Challenge(
                title=f"Repo Challenge {idx}",
                slug=f"repo-challenge-{idx}",
                description="Repository pagination test challenge",
                category=ChallengeCategory.CODING,
                difficulty=ChallengeDifficulty.EASY,
                status=ChallengeStatus.PUBLISHED,
                xp_reward=100 + idx * 50,
                creator_id=u.id,
            )
        )

    items, meta = ch_repo.list_paginated(
        PaginationParams(page=1, page_size=2),
        sort=SortParams(sort_by="xp_reward", sort_dir="desc"),
        allowed_sort_fields={"xp_reward", "created_at"},
    )
    assert len(items) == 2
    assert items[0].xp_reward >= items[1].xp_reward
    assert meta.total >= 3
    assert meta.has_next is True

    sliced, list_meta = paginate_list([10, 20, 30, 40, 50], PaginationParams(page=2, page_size=2))
    assert sliced == [30, 40]
    assert list_meta.total_pages == 3
    assert list_meta.has_prev is True

    org_repo = OrganizationRepository(db_session)
    org = org_repo.create(
        Organization(name="Repo Org", slug="repo-org", invite_code="REPO-ORG-01", owner_id=u.id)
    )
    assert org_repo.get_by_slug("repo-org").id == org.id
    assert org_repo.is_member(org.id, u.id) is False


def test_event_bus_and_metrics_collector():
    bus = EventBus()
    seen: list[int] = []

    def broken_handler(_ev):
        raise ValueError("boom")

    def healthy_handler(ev: ChallengeSubmittedEvent):
        seen.append(ev.challenge_id)

    bus.subscribe("challenge.submitted", broken_handler)
    bus.subscribe("challenge.submitted", healthy_handler)
    count = bus.publish(ChallengeSubmittedEvent(actor_id=1, challenge_id=42, submission_id=7, score=95.0))
    assert count == 1
    assert seen == [42]
    assert bus.registered_topics()["challenge.submitted"] == 2

    collector = MetricsCollector()
    collector.record("GET", "/health", 200, 12.5)
    collector.record("GET", "/health", 500, 45.0)
    snap = collector.snapshot()
    assert snap["total_requests"] == 2
    assert snap["total_errors"] == 1
    assert snap["routes"]["GET /health"]["count"] == 2


def test_system_probes_and_metrics_rbac(client, db_session: Session):
    live = client.get("/api/v1/system/health/live")
    assert live.status_code == 200
    assert live.json()["status"] == "alive"

    ready = client.get("/api/v1/system/health/ready")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"
    assert ready.json()["checks"]["database"] == "ok"

    # Participant cannot view /system/metrics
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "sys_part@questarena.dev",
            "username": "sys_part",
            "full_name": "Sys Participant",
            "password": "Password123!",
        },
    )
    assert reg.status_code == 201
    part_token = reg.json()["tokens"]["access_token"]
    forbidden = client.get(
        "/api/v1/system/metrics",
        headers={"Authorization": f"Bearer {part_token}"},
    )
    assert forbidden.status_code == 403

    # Promote to ADMIN in DB and verify metrics endpoint
    user = db_session.query(User).filter(User.email == "sys_part@questarena.dev").first()
    user.role = UserRole.ADMIN
    db_session.commit()

    ok = client.get(
        "/api/v1/system/metrics",
        headers={"Authorization": f"Bearer {part_token}"},
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body["total_requests"] >= 3
    assert "routes" in body
