from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.responses import PaginationMeta, PaginationParams
from app.models.challenge import Challenge, ChallengeCategory, ChallengeStatus, Submission
from app.models.notification import Notification
from app.models.organization import Organization, OrganizationMember
from app.models.tournament import Tournament, TournamentStatus
from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """Data access helpers for user accounts and profile lookups."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, User, resource_name="User")

    def get_by_email(self, email: str) -> User | None:
        return self.query().filter(User.email == email.strip().lower()).first()

    def get_by_username(self, username: str) -> User | None:
        return self.query().filter(User.username == username.strip()).first()

    def search_active(self, term: str, limit: int = 20) -> list[User]:
        like = f"%{term.strip()}%"
        return (
            self.query()
            .filter(User.is_active.is_(True))
            .filter(or_(User.username.ilike(like), User.full_name.ilike(like)))
            .order_by(User.xp.desc())
            .limit(limit)
            .all()
        )


class ChallengeRepository(BaseRepository[Challenge]):
    """Data access helpers for challenges across categories and organizations."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, Challenge, resource_name="Challenge")

    def list_published(
        self,
        params: PaginationParams,
        *,
        category: ChallengeCategory | None = None,
        organization_id: int | None = None,
    ) -> tuple[list[Challenge], PaginationMeta]:
        q = self.query().filter(Challenge.status == ChallengeStatus.PUBLISHED)
        if category is not None:
            q = q.filter(Challenge.category == category)
        if organization_id is not None:
            q = q.filter(Challenge.organization_id == organization_id)
        else:
            q = q.filter(Challenge.organization_id.is_(None))
        q = q.order_by(Challenge.created_at.desc())
        return self.list_paginated(params, query=q)


class SubmissionRepository(BaseRepository[Submission]):
    """Data access helpers for challenge submissions."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, Submission, resource_name="Submission")

    def list_for_user(self, user_id: int, challenge_id: int | None = None) -> list[Submission]:
        q = self.query().filter(Submission.user_id == user_id)
        if challenge_id is not None:
            q = q.filter(Submission.challenge_id == challenge_id)
        return q.order_by(Submission.created_at.desc()).all()


class TournamentRepository(BaseRepository[Tournament]):
    """Data access helpers for competitive tournaments."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, Tournament, resource_name="Tournament")

    def list_by_status(self, status: TournamentStatus | None = None) -> list[Tournament]:
        q = self.query()
        if status is not None:
            q = q.filter(Tournament.status == status)
        return q.order_by(Tournament.created_at.desc()).all()


class OrganizationRepository(BaseRepository[Organization]):
    """Data access helpers for tenant organizations and membership checks."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, Organization, resource_name="Organization")

    def get_by_slug(self, slug: str) -> Organization | None:
        return self.query().filter(Organization.slug == slug.strip().lower()).first()

    def is_member(self, organization_id: int, user_id: int) -> bool:
        return (
            self.db.query(OrganizationMember)
            .filter(
                OrganizationMember.organization_id == organization_id,
                OrganizationMember.user_id == user_id,
            )
            .first()
            is not None
        )


class NotificationRepository(BaseRepository[Notification]):
    """Data access helpers for user notifications."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, Notification, resource_name="Notification")

    def unread_count(self, user_id: int) -> int:
        return (
            self.query()
            .filter(Notification.user_id == user_id, Notification.is_read.is_(False))
            .count()
        )
