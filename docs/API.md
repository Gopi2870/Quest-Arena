# QuestArena API v1 Reference

Base URL: `/api/v1` (Health check at `GET /health`).

## Authentication (`/auth`)
- `POST /auth/register` — Register a new user and return JWT access + refresh tokens.
- `POST /auth/login` — Authenticate with email and password.
- `POST /auth/refresh` — Exchange refresh token for new token pair.
- `GET /auth/me` — Get current authenticated user profile.
- `PATCH /auth/me` — Update current user's profile (`full_name`, `bio`).
- `GET /auth/users` — List all users (`admin` role required).

## Challenges (`/challenges`)
- `GET /challenges` — List public published challenges (filter by `category`, `difficulty`, `search`, `my_created`).
- `POST /challenges` — Create a new challenge (`coding`, `quiz`, `aptitude`, `design`).
- `GET /challenges/{id}` — Get challenge details.
- `PATCH /challenges/{id}` — Update challenge (creator or admin).
- `DELETE /challenges/{id}` — Delete challenge (creator or admin).
- `POST /challenges/{id}/register` — Enroll in a challenge.
- `GET /challenges/my/participations` — List current user's participations.
- `GET /challenges/{id}/submissions` — List submissions.
- `POST /challenges/{id}/submissions` — Submit solution (auto-grades coding/quiz/aptitude and awards XP idempotently).

## Assessment Engines (`/assessments`)
- `POST /assessments/coding/run` — Dry-run code in configured sandbox (`local`, `mock`, `piston`, `judge0`).
- `GET /assessments/design/{submission_id}/reviews` — List rubric reviews for a design submission.
- `POST /assessments/design/{submission_id}/reviews` — Submit rubric review (reviewer, creator, or admin).

## Gamification (`/gamification`)
- `GET /gamification/leaderboard` — Live global XP leaderboard.
- `GET /gamification/me/xp-history` — Current user's XP transaction ledger.
- `GET /gamification/badges` — List badges and unlock status.

## Teams & Tournaments (`/teams`, `/tournaments`)
- `POST /teams`, `POST /teams/join`, `GET /teams/my`, `GET /teams`
- `GET /tournaments`, `POST /tournaments`, `GET /tournaments/{id}`
- `POST /tournaments/{id}/register`, `POST /tournaments/{id}/start`, `POST /tournaments/{id}/matches/{match_id}/result`

## AI Intelligence (`/ai`)
- `GET /ai/recommendations` — Personalized challenge recommendations.
- `POST /ai/feedback` — AI coaching feedback for code, design, or quiz attempts.
- `POST /ai/generate-quiz` — Generate structured quiz questions by topic & difficulty.
- `GET /ai/history` — User's AI interaction logs.

## Organizations (`/organizations`)
- `POST /organizations`, `GET /organizations/my`, `POST /organizations/join`
- `GET /organizations/{org_id}/challenges`, `POST /organizations/{org_id}/challenges`
- `GET /organizations/{org_id}/analytics`

## Business & Billing (`/billing`)
- `GET /billing/plans`, `GET /billing/subscription`, `POST /billing/checkout`, `POST /billing/cancel`, `GET /billing/invoices`
