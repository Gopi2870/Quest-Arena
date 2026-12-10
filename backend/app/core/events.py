import inspect
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from app.core.logging import get_logger

logger = get_logger("events")


@dataclass(slots=True)
class DomainEvent:
    """Base immutable payload for internal domain events."""

    event_type: str
    actor_id: int | None = None
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ChallengeSubmittedEvent(DomainEvent):
    challenge_id: int = 0
    submission_id: int = 0
    score: float = 0.0
    event_type: str = field(default="challenge.submitted", init=False)


@dataclass(slots=True)
class TournamentMatchCompletedEvent(DomainEvent):
    tournament_id: int = 0
    match_id: int = 0
    winner_id: int | None = None
    event_type: str = field(default="tournament.match_completed", init=False)


@dataclass(slots=True)
class UserLeveledUpEvent(DomainEvent):
    new_level: int = 1
    total_xp: int = 0
    event_type: str = field(default="user.leveled_up", init=False)


@dataclass(slots=True)
class OrganizationMemberJoinedEvent(DomainEvent):
    organization_id: int = 0
    role: str = "MEMBER"
    event_type: str = field(default="organization.member_joined", init=False)


@dataclass(slots=True)
class SubscriptionChangedEvent(DomainEvent):
    plan_tier: str = "free"
    status: str = "active"
    event_type: str = field(default="billing.subscription_changed", init=False)


EventHandler = Callable[[DomainEvent], Any]


class EventBus:
    """Lightweight synchronous/async domain event dispatcher with fault isolation."""

    def __init__(self) -> None:
        self._subscribers: dict[str, list[EventHandler]] = defaultdict(list)

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        if handler not in self._subscribers[event_type]:
            self._subscribers[event_type].append(handler)

    def unsubscribe(self, event_type: str, handler: EventHandler) -> None:
        handlers = self._subscribers.get(event_type, [])
        if handler in handlers:
            handlers.remove(handler)

    def registered_topics(self) -> dict[str, int]:
        return {topic: len(handlers) for topic, handlers in self._subscribers.items() if handlers}

    def publish(self, event: DomainEvent) -> int:
        """Dispatch an event to all registered synchronous handlers, isolating failures."""
        dispatched = 0
        for handler in list(self._subscribers.get(event.event_type, [])):
            try:
                result = handler(event)
                if inspect.isawaitable(result):
                    logger.warning("Async handler %s skipped in sync publish", handler.__name__)
                    continue
                dispatched += 1
            except Exception:
                logger.exception("Domain event handler failed for %s", event.event_type)
        return dispatched

    async def publish_async(self, event: DomainEvent) -> int:
        """Dispatch an event to both sync and async handlers, isolating failures."""
        dispatched = 0
        for handler in list(self._subscribers.get(event.event_type, [])):
            try:
                result = handler(event)
                if inspect.isawaitable(result):
                    await result
                dispatched += 1
            except Exception:
                logger.exception("Async domain event handler failed for %s", event.event_type)
        return dispatched


event_bus = EventBus()
