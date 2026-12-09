# Changelog

All notable verified changes to QuestArena are documented in this file.

## [Unreleased] - Phase 1 Foundation & 15K Milestone
- Added structured domain exception hierarchy (`QuestArenaError`, `NotFoundError`, `ConflictError`, `ForbiddenError`, `ValidationDomainError`, `RateLimitExceededError`, `ExternalServiceError`) and global FastAPI exception handlers in `backend/app/core/exceptions.py`.
- Added shared `PaginationParams`, `PaginationMeta`, `PaginatedResponse`, `MessageResponse`, and `paginate_query` helpers in `backend/app/core/responses.py`.
- Added `X-Request-ID`, `X-Process-Time-Ms`, `Permissions-Policy`, `X-XSS-Protection`, `Cache-Control: no-store` on `/api/v1/auth`, and OpenAPI tag metadata in `backend/app/main.py`.
- Added `GET /api/v1/rewards/summary` endpoint in `backend/app/api/v1/rewards.py`.
- Added React `ErrorBoundary` component and skip-to-content / `aria-current` accessibility enhancements in `frontend/src/components/Layout.tsx`.
- Added `backend/tests/test_foundation_errors_and_pagination.py` and `ErrorBoundary` Vitest coverage.
- Added `docs/LOCAL_SETUP.md`, `docs/SECURITY.md`, and `docs/TESTING.md`.

## [v2.1.x] - Prior Verified Releases
- `c0cff74`: Daily check-in rewards, referral invites, challenge discussions, org cohorts, and security header tests.
- `9cd8be7`: Forkable code snippets playground and squad roster & chat UI.
- `4b9973d`: Peer mentorship profiles, sessions, XP bounties, and API docs.
- `a397d99`: Collaborative study rooms, shared notes, and extended achievement badges.
- `dde0d8c`: Competitive seasons, rank tiers, peer editorial solutions, and sandbox provider tests.
