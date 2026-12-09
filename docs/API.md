# QuestArena API v1 Reference

Base URL: `/api/v1` (Health check at `GET /health`).

## Authentication, Users & Security (`/auth`, `/users`, `/audit-logs`)
- `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `GET /auth/me`, `PATCH /auth/me`, `GET /auth/users`
- `GET /users/{username}`, `POST /users/me/change-password`
- `GET /users/me/sessions`, `POST /users/me/sessions/{id}/revoke`, `POST /users/me/sessions/revoke-all`
- `GET /users/me/api-keys`, `POST /users/me/api-keys`, `DELETE /users/me/api-keys/{id}`
- `PATCH /users/{user_id}/role`, `GET /audit-logs`

## Challenges, Assessments, Quality & Solutions (`/challenges`, `/assessments`, `/evaluator`, `/question-bank`, `/solutions`)
- `GET /challenges`, `POST /challenges`, `GET /challenges/{id}`, `PATCH /challenges/{id}`, `DELETE /challenges/{id}`
- `POST /challenges/{id}/register`, `GET /challenges/my/participations`, `GET /challenges/{id}/submissions`, `POST /challenges/{id}/submissions`
- `GET /challenges/bookmarks/my`, `POST /challenges/{id}/bookmark`, `GET /challenges/{id}/comments`, `POST /challenges/{id}/comments`, `POST /challenges/comments/{id}/upvote`
- `GET /challenges/{id}/analytics`, `POST /challenges/code-quality`, `GET /challenges/submissions/{id}/execution-job`
- `POST /assessments/coding/run`, `GET /assessments/design/{id}/reviews`, `POST /assessments/design/{id}/reviews`
- `GET /evaluator/pending-designs`, `GET /evaluator/organizer/overview`, `POST /evaluator/challenges/{id}/archive`
- `GET /question-bank`, `POST /question-bank`, `POST /question-bank/{id}/clone-to-challenge/{challenge_id}`
- `GET /solutions/challenge/{id}`, `POST /solutions/challenge/{id}`, `POST /solutions/{id}/upvote`

## Real-Time Arena & Matchmaking (`/arena`, `/ws/arena`, `/matchmaking`)
- `GET /arena/rooms`, `POST /arena/rooms`, `POST /arena/seed`
- `WS /api/v1/ws/arena/{room_code}?username=...`
- `POST /matchmaking/queue`, `DELETE /matchmaking/queue`, `GET /matchmaking/elo-leaderboard`, `POST /matchmaking/duel-result`

## Gamification, Seasons & Portfolio (`/gamification`, `/seasons`, `/portfolio`)
- `GET /gamification/leaderboard`, `GET /gamification/leaderboard/category/{category}`, `GET /gamification/daily-quests`, `GET /gamification/me/xp-history`, `GET /gamification/badges`
- `GET /seasons`, `POST /seasons`, `POST /seasons/{id}/record-xp`, `GET /seasons/{id}/leaderboard`
- `POST /portfolio/certificates/issue/{challenge_id}`, `GET /portfolio/certificates/verify/{code}`, `GET /portfolio/me`

## Teams, Tournaments, Study Rooms & Mentorship (`/teams`, `/tournaments`, `/study-rooms`, `/mentorship`)
- `POST /teams`, `POST /teams/join`, `GET /teams/my`, `GET /teams`, `GET /teams/{id}/members`, `POST /teams/{id}/leave`, `GET /teams/{id}/messages`, `POST /teams/{id}/messages`
- `GET /tournaments`, `POST /tournaments`, `GET /tournaments/{id}`, `POST /tournaments/{id}/register`, `POST /tournaments/{id}/start`, `POST /tournaments/{id}/matches/{match_id}/result`, `GET /tournaments/{id}/standings`
- `GET /study-rooms`, `POST /study-rooms`, `POST /study-rooms/join`, `GET /study-rooms/{id}/notes`, `POST /study-rooms/{id}/notes`
- `GET /mentorship/mentors`, `POST /mentorship/become-mentor`, `GET /mentorship/sessions/my`, `POST /mentorship/sessions`, `POST /mentorship/sessions/{id}/complete`

## AI & ML Intelligence (`/ai`)
- `GET /ai/recommendations`, `POST /ai/feedback`, `POST /ai/generate-quiz`, `GET /ai/history`
- `GET /ai/skill-gaps`, `GET /ai/adaptive-difficulty`, `GET /ai/predict-performance`
- `POST /ai/explain-code`, `POST /ai/generate-challenge`, `GET /ai/learning-paths`, `POST /ai/learning-paths`
- `GET /ai/mentor/history`, `POST /ai/mentor/chat`, `GET /ai/prompts`, `POST /ai/prompts`, `POST /ai/ratings`, `GET /ai/monitoring`

## Organizations, Analytics, Notifications, Webhooks, Billing & Admin
- `POST /organizations`, `GET /organizations/my`, `POST /organizations/join`, `GET /organizations/{id}/challenges`, `POST /organizations/{id}/challenges`, `GET /organizations/{id}/analytics`
- `GET /organizations/{id}/cohorts`, `POST /organizations/{id}/cohorts`, `POST /organizations/{id}/cohorts/{cid}/members`, `GET /organizations/{id}/announcements`, `POST /organizations/{id}/announcements`
- `GET /analytics/user/timeline`, `GET /analytics/user/matrix`, `GET /analytics/export/submissions.csv`
- `GET /notifications`, `POST /notifications/{id}/read`, `POST /notifications/read-all`, `GET /notifications/preferences`, `PUT /notifications/preferences`
- `GET /webhooks`, `POST /webhooks`, `POST /webhooks/{id}/test`, `GET /webhooks/{id}/deliveries`, `DELETE /webhooks/{id}`
- `GET /billing/plans`, `GET /billing/subscription`, `POST /billing/checkout`, `POST /billing/cancel`, `GET /billing/invoices`, `POST /billing/promo-codes`, `POST /billing/webhook/stripe`
- `GET /admin/metrics`, `GET /admin/feature-flags`, `PUT /admin/feature-flags/{key}`, `POST /admin/users/{id}/status`
