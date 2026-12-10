import time

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.cache import TTLCache, cache_aside
from app.models.user import User, UserRole


def test_ttl_cache_hit_rate_and_invalidation():
    cache = TTLCache(max_entries=100)
    calls = 0

    def expensive():
        nonlocal calls
        calls += 1
        return {"leaderboard": [1, 2, 3]}

    first = cache_aside(cache, "lb:global", 30.0, expensive)
    second = cache_aside(cache, "lb:global", 30.0, expensive)
    assert first == second
    assert calls == 1
    assert cache.stats()["hits"] == 1
    assert cache.stats()["misses"] == 1

    removed = cache.invalidate_prefix("lb:")
    assert removed == 1
    cache_aside(cache, "lb:global", 30.0, expensive)
    assert calls == 2


def test_leaderboard_query_benchmark(db_session: Session):
    users = [
        User(
            email=f"bench_{i}@questarena.dev",
            username=f"bench_{i}",
            full_name=f"Bench {i}",
            hashed_password="h",
            role=UserRole.USER,
            xp=i * 10,
        )
        for i in range(100)
    ]
    db_session.add_all(users)
    db_session.commit()

    started = time.perf_counter()
    top_20 = db_session.scalars(select(User).order_by(User.xp.desc()).limit(20)).all()
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    assert len(top_20) == 20
    assert top_20[0].xp >= top_20[-1].xp
    assert elapsed_ms < 500.0
