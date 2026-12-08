from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.challenge import (
    ChallengeCategory,
    ChallengeDifficulty,
    ChallengeStatus,
    ParticipationStatus,
    SubmissionStatus,
)


class ChallengeCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10)
    category: ChallengeCategory
    difficulty: ChallengeDifficulty = ChallengeDifficulty.MEDIUM
    status: ChallengeStatus = ChallengeStatus.PUBLISHED
    xp_reward: int = Field(default=100, ge=10, le=5000)
    time_limit_minutes: int = Field(default=30, ge=1, le=480)
    max_attempts: int = Field(default=5, ge=1, le=100)
    is_private: bool = False
    organization_id: int | None = None
    config: dict[str, Any] = Field(default_factory=dict)


class ChallengeUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, min_length=10)
    difficulty: ChallengeDifficulty | None = None
    status: ChallengeStatus | None = None
    xp_reward: int | None = Field(default=None, ge=10, le=5000)
    time_limit_minutes: int | None = Field(default=None, ge=1, le=480)
    max_attempts: int | None = Field(default=None, ge=1, le=100)
    is_private: bool | None = None
    config: dict[str, Any] | None = None


class ChallengeOut(BaseModel):
    id: int
    title: str
    slug: str
    description: str
    category: ChallengeCategory
    difficulty: ChallengeDifficulty
    status: ChallengeStatus
    xp_reward: int
    time_limit_minutes: int
    max_attempts: int
    is_private: bool
    organization_id: int | None
    config: dict[str, Any]
    creator_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ParticipationOut(BaseModel):
    id: int
    challenge_id: int
    user_id: int
    status: ParticipationStatus
    registered_at: datetime
    completed_at: datetime | None

    model_config = {"from_attributes": True}


class SubmissionCreate(BaseModel):
    payload: dict[str, Any] = Field(default_factory=dict)


class SubmissionOut(BaseModel):
    id: int
    challenge_id: int
    user_id: int
    category: ChallengeCategory
    payload: dict[str, Any]
    score: float
    max_score: float
    passed: bool
    status: SubmissionStatus
    feedback: dict[str, Any]
    attempt_number: int
    submitted_at: datetime
    graded_at: datetime | None

    model_config = {"from_attributes": True}
