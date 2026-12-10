# Changelog

All notable verified changes to QuestArena are documented in this file.

## [v2.49.0] - 10-PR Batch #10 (PRs #91-#100)
- **PR #91**: Added `GET /seasons/active` and `GET /seasons/my-history` in `backend/app/api/v1/seasons.py`.
- **PR #92**: Added `GET /communications/messages/unread-count` and `POST /communications/conversations/{peer_username}/read` in `backend/app/api/v1/communications_v15.py`.
- **PR #93**: Added `GET /rewards/referrals/validate/{referral_code}` and `GET /rewards/referrals/my` in `backend/app/api/v1/rewards.py`.
- **PR #94**: Added `GET /coding/my-stats` and `GET /coding/my-submissions` (with `language` filter) in `backend/app/api/v1/coding_engine.py`.
- **PR #95**: Added `GET /quiz/sessions/my-stats` in `backend/app/api/v1/quiz_sessions_pr14.py`.
- **PR #96**: Added `status_filter` & `job_type` filters on `GET /jobs/my` and owner/admin-guarded `POST /jobs/{job_id}/cancel` in `backend/app/api/v1/jobs_v31.py`.
- **PR #97**: Added `GET /security/v2/my-checklist` in `backend/app/api/v1/security_v26.py`.
- **PR #98**: Connected `frontend/src/pages/SettingsPage.tsx` to `GET /security/v2/my-checklist` and added Batch #10 integration tests in `frontend/src/pages/pages_batch10.test.tsx`.
- **PR #99**: Added Batch #10 cross-user isolation boundary tests in `backend/tests/test_security_batch10_pr99.py`.
- **PR #100**: Added Batch #10 cross-subsystem regression (`test_batch10_regression_pr100.py`), updated `CHANGELOG.md`, and ran full-stack verification.

## [v2.48.0] - 10-PR Batch #9 (PRs #81-#90)
- **PR #81**: Added `GET /question-bank/random-set` and `GET /question-bank/my` in `backend/app/api/v1/question_bank.py`.
- **PR #82**: Added `GET /gamification/ledger/history` (direction/pagination) and `GET /gamification/rewards/popular` in `backend/app/api/v1/gamification_v8.py`.
- **PR #83**: Added member-guarded `GET /organizations/{org_id}/summary` and `GET /organizations/{org_id}/members/search` in `backend/app/api/v1/org_ext.py`.
- **PR #84**: Added `GET /portfolio/certificates/my` and `GET /portfolio/directory` in `backend/app/api/v1/portfolio.py`.
- **PR #85**: Added `GET /ai/my-interactions` and `GET /ai/my-summary` in `backend/app/api/v1/ai_v7.py`.
- **PR #86**: Added `GET /matchmaking/stats` and `GET /matchmaking/rating/me` in `backend/app/api/v1/matchmaking.py`.
- **PR #87**: Added `GET /designs/submissions/my` and `GET /designs/submissions/my/summary` in `backend/app/api/v1/design_engine.py`.
- **PR #88**: Added `Random Set` button to `frontend/src/pages/QuestionBankPage.tsx` and Batch #9 integration tests in `frontend/src/pages/pages_batch9.test.tsx`.
- **PR #89**: Added Batch #9 cross-user and privacy boundary tests in `backend/tests/test_security_batch9_pr89.py`.
- **PR #90**: Added Batch #9 cross-subsystem regression (`test_batch9_regression_pr90.py`), updated `CHANGELOG.md`, and ran full-stack verification.

## [v2.47.0] - 10-PR Batch #8 (PRs #71-#80)
- **PR #71**: Added `q` & `status_filter` query filters to `GET /arena/rooms`, plus `GET /arena/stats` and `GET /arena/rooms/{room_code}/summary` in `backend/app/api/v1/realtime.py`.
- **PR #72**: Added `GET /snippets/popular` (with optional `language` filter) and `GET /snippets/stats` in `backend/app/api/v1/snippets.py`.
- **PR #73**: Added `topic` & `q` filters to `GET /study-rooms`, `GET /study-rooms/my`, and member-guarded `GET /study-rooms/{room_id}/summary` in `backend/app/api/v1/study_rooms.py`.
- **PR #74**: Added `GET /mentorship/stats` and `GET /mentorship/my-summary` in `backend/app/api/v1/mentorship.py`.
- **PR #75**: Added `GET /solutions/my`, `GET /solutions/my/stats`, and `GET /solutions/top` in `backend/app/api/v1/solutions.py`.
- **PR #76**: Added `GET /webhooks/summary` and owner-guarded `GET /webhooks/{webhook_id}/health` in `backend/app/api/v1/webhooks.py`.
- **PR #77**: Added `GET /billing/summary` and `tier`/`limit` filtering on `GET /billing/invoices` in `backend/app/api/v1/billing.py`.
- **PR #78**: Connected `frontend/src/pages/BillingPage.tsx` to `GET /billing/summary` and added Batch #8 integration tests in `frontend/src/pages/pages_batch8.test.tsx`.
- **PR #79**: Added Batch #8 cross-user and privacy boundary tests in `backend/tests/test_security_batch8_pr79.py`.
- **PR #80**: Added Batch #8 cross-subsystem regression (`test_batch8_regression_pr80.py`), updated `CHANGELOG.md`, and ran full-stack verification.

## [v2.46.0] - 10-PR Batch #7 (PRs #61-#70)
- **PR #61**: Added `GET /tournaments/v2/my-matches` and `/my-stats` for participants in `backend/app/api/v1/tournaments_v23.py`.
- **PR #62**: Added `GET /teams/directory`, `GET /teams/my-requests`, and `DELETE /teams/{team_id}/join-requests/my` in `backend/app/api/v1/teams_v10.py`.
- **PR #63**: Added `GET /challenges/{challenge_id}/leaderboard` and organizer/admin-guarded `GET /challenges/{challenge_id}/participants/export` CSV endpoint in `backend/app/api/v1/challenge_v3.py`.
- **PR #64**: Added `GET /evaluator/my-assignments` (with `status_filter`) and `GET /evaluator/my-reviews` in `backend/app/api/v1/evaluator.py`.
- **PR #65**: Added `GET /notifications/digest` and `DELETE /notifications/clear-read` in `backend/app/api/v1/notifications.py`.
- **PR #66**: Added `GET /analytics/user/summary` and `/user/difficulty-breakdown` in `backend/app/api/v1/analytics.py`.
- **PR #67**: Added admin-only `GET /admin/audit-logs` (filterable by `action_prefix`, `resource_type`, `user_id`) and `GET /admin/users/summary` in `backend/app/api/v1/admin.py`.
- **PR #68**: Added `Clear Read` button to `frontend/src/pages/NotificationsPage.tsx` and Batch #7 integration tests in `frontend/src/pages/pages_batch7.test.tsx`.
- **PR #69**: Added cross-tenant and role authorization boundary tests in `backend/tests/test_security_boundaries_pr69.py`.
- **PR #70**: Added Batch #7 cross-subsystem regression (`test_batch7_regression_pr70.py`), updated `CHANGELOG.md`, and ran full-stack verification.

## [v2.45.0] - 10-PR Batch #6 (PRs #51-#60)
- **PR #51**: Added `GET /gamification/leaderboard/me` and `/summary` in `backend/app/api/v1/gamification.py`, plus the My Global Rank banner in `frontend/src/pages/LeaderboardPage.tsx`.
- **PR #52**: Added `GET /coding/submissions/{submission_id}/diagnostics` with hidden-test redaction in `backend/app/api/v1/coding_engine.py`.
- **PR #53**: Added `GET /quiz/sessions/my` and `/sessions/{session_id}/review` (blocked while `in_progress`) in `backend/app/api/v1/quiz_sessions_pr14.py`.
- **PR #54**: Added `GET /aptitude/history/my` and `/aptitude/leaderboard` in `backend/app/api/v1/aptitude.py`.
- **PR #55**: Added `GET /ai/code-review/history` and `/trend` in `backend/app/api/v1/ai_v7.py`.
- **PR #56**: Added `GET`/`DELETE /organizations/{org_id}/cohorts/{cohort_id}/members` and `DELETE /organizations/{org_id}/announcements/{announcement_id}` in `backend/app/api/v1/org_ext.py`.
- **PR #57**: Added `GET /billing/paid-events/my-tickets`, host/admin ticket roster `GET /billing/paid-events/{event_id}/tickets`, and idempotent `POST /billing/paid-events/{event_id}/tickets/{ticket_id}/check-in` in `backend/app/api/v1/billing_v14.py`.
- **PR #58**: Added `success_only` & `limit` query filters to `GET /auth/login-history` and `GET /auth/security-overview` in `backend/app/api/v1/auth_identity.py`.
- **PR #59**: Added Batch #6 frontend integration tests (`frontend/src/pages/pages_batch6.test.tsx`) for `LeaderboardPage` and `SettingsPage`.
- **PR #60**: Added Batch #6 cross-subsystem regression (`test_batch6_regression_pr60.py`), updated `CHANGELOG.md`, and ran full-stack verification.

## [v2.44.0] - 10-PR Batch #5 (PRs #41-#50)
- **PR #41**: Added category filtering on `GET /challenges/bookmarks/my`, cross-challenge `parent_id` validation on comments, and author-guarded `PATCH`/`DELETE /challenges/comments/{id}`.
- **PR #42**: Added `GET /evaluator/workload` and role-guarded `GET /evaluator/calibration` endpoints in `backend/app/api/v1/evaluator.py`.
- **PR #43**: Added owner-guarded `POST /ai/learning-paths/{id}/complete-step` with progress recalculation, `DELETE /ai/learning-paths/{id}`, and `DELETE /ai/mentor/history`.
- **PR #44**: Added `GET /jobs/stats`, admin `POST /jobs/admin/{job_id}/replay`, and `POST /jobs/admin/cleanup-idempotency`.
- **PR #45**: Added `POST /security/v2/scan-text` for secret/XSS detection and admin `GET /security/v2/events/summary`.
- **PR #46**: Added `GET /tournaments/v2/{tournament_id}/bracket-summary` with round-by-round completion metrics.
- **PR #47**: Added `GET /rewards/checkins/history`, `GET /rewards/referrals/leaderboard`, and double-referral-redemption prevention (`409`).
- **PR #48**: Added `db_latency_ms` to `GET /system/health/ready`, `GET /system/version`, and admin-guarded `GET /system/diagnostics`.
- **PR #49**: Fixed `Layout.tsx` unread notification badge to support `NotificationFeedOut` (`{ unread_count, items }`) and added `frontend/src/components/ui/ErrorBoundary.test.tsx`.
- **PR #50**: Added Batch #5 cross-subsystem regression (`test_batch5_regression_pr50.py`), updated `CHANGELOG.md`, and ran full-stack verification.

## [v2.43.0] - 10-PR Batch #4 (PRs #31-#40)
- **PR #31**: Added `GET /seasons/{id}/standings/my`, admin-only `POST /seasons/{id}/close`, idempotent `POST /seasons/{id}/claim-reward`, and `SeasonsPage.tsx` Claim Season Reward UI.
- **PR #32**: Added `SolutionVote` model + migration `0043_solution_votes_pr32`, per-user upvote deduplication, `DELETE /solutions/{id}/upvote`, language filtering, and author-guarded `PATCH`/`DELETE /solutions/{id}`.
- **PR #33**: Added `GET /notifications/unread-summary`, category filtering on `GET /notifications`, `POST /notifications/read-category/{category}`, and owner-guarded `DELETE /notifications/{id}`.
- **PR #34**: Added `GET /communications/messages/sent`, `GET /communications/conversations` with unread counts, `GET /communications/conversations/{peer_username}`, and owner-guarded `DELETE /communications/reminders/{id}`.
- **PR #35**: Added captain-guarded `POST /teams/{id}/regenerate-invite`, `POST /teams/{id}/transfer-captain`, and `DELETE /teams/{id}/members/{user_id}`.
- **PR #36**: Added `POST /billing/promo-codes/validate`, admin `GET /billing/promo-codes` & `POST /billing/promo-codes/{id}/deactivate`, and `GET /billing/invoices/export` CSV endpoint.
- **PR #37**: Added `GET /admin/feature-flags/{key}/check`, `DELETE /admin/feature-flags/{key}` with audit log, `POST /admin/users/{id}/role` with self-demotion guard, and `GET /admin/audit-logs/export` CSV endpoint.
- **PR #38**: Added prompt injection safety guard on `POST /ai/v3/prompts`, `GET /ai/v3/prompts/active`, admin rollback `POST /ai/v3/prompts/{id}/activate`, and `GET /ai/v3/prompts/metrics`.
- **PR #39**: Enforced same-password rejection and active-session revocation on password change, API key scope validation & 10-key cap, and `GET /users/me/security-activity`.
- **PR #40**: Added Batch #4 Vitest tests (`pages_batch4.test.tsx`), backend cross-subsystem regression (`test_batch4_regression_pr40.py`), and full-stack verification.

## [v2.42.0] - 10-PR Batch #3 (PRs #21-#30)
- **PR #21**: Added `ArenaMatchEvent` model, migration `0040_arena_telemetry_pr21`, `GET /arena/rooms/{code}/events`, authenticated `rematch`/`forfeit` endpoints, `GET /matchmaking/history/my`, and `LiveArenaPage.tsx` integration.
- **PR #22**: Added `GET /snippets/templates` multi-language starters, `GET /snippets/my`, owner-guarded `PATCH /snippets/{id}`, language/search filtering, and `PlaygroundPage.tsx` template selector.
- **PR #23**: Added `POST /question-bank/bulk-import` with validation/skip reporting, `GET /question-bank/stats`, difficulty filtering, author-guarded `DELETE /question-bank/{id}`, and `QuestionBankPage.tsx` stats/filter UI.
- **PR #24**: Added `GET /designs/submissions/{id}/versions`, owner-guarded `POST /designs/submissions/{id}/revision-request/{rev_id}/resolve`, and `GET /designs/submissions/{id}/rubric-summary`.
- **PR #25**: Added `MentorshipGoal` model, migration `0041_mentorship_goals_pr25`, `POST /mentorship/availability` toggle & enforcement, mentor-only `accept`, and participant-guarded session goals CRUD/toggle.
- **PR #26**: Added `StudyRoomTask` & `StudyRoomTimer` models, migration `0042_study_room_tasks_pr26`, member-guarded task checklist endpoints, and host-only Pomodoro timer & room close controls.
- **PR #27**: Fixed `holder_username` in certificate verification, added XSS-escaped `GET /portfolio/certificates/{code}/printable`, added `POST /portfolio/public/{username}/endorse-skill`, and updated `PortfolioPage.tsx`.
- **PR #28**: Added organizer-guarded `GET /analytics/v2/organizer/challenges/{id}/funnel` and `/export` CSV endpoints, plus funnel view in `OrganizerDashboardPage.tsx`.
- **PR #29**: Added webhook URL scheme validation, `POST /webhooks/{id}/rotate-secret`, `/toggle`, `/deliveries/{id}/retry`, and `DeveloperPortalPage.tsx` controls.
- **PR #30**: Added Batch #3 frontend Vitest tests (`pages_batch3.test.tsx`), backend cross-subsystem regression (`test_batch3_regression_pr30.py`), and full-stack verification.

## [v2.41.0] - 10-PR Batch #2 (PRs #11-#20)
- **PR #11**: Added unique JWT `jti` claims, refresh-token rotation with reuse detection (revoking all user sessions + audit logging), and `POST /api/v1/users/me/sessions/cleanup-expired` (`backend/app/core/security.py`, `backend/app/api/v1/auth.py`, `backend/app/api/v1/users.py`).
- **PR #12**: Enforced `ChallengeStatus.PUBLISHED` and `AssessmentScheduleWindow` deadline guards on challenge registration/submission, and added `POST /challenges/{id}/transition` & `GET /challenges/{id}/eligibility` (`backend/app/api/v1/challenges.py`).
- **PR #13**: Added coding execution failure classification, `GET /coding/jobs/{job_id}` job status tracking, timeout status preservation, and idempotent XP award on retry (`backend/app/api/v1/coding_engine.py`).
- **PR #14**: Added `QuizSession` model, migration `0039_quiz_sessions_pr14`, and `/api/v1/quiz/sessions/start|answers|submit` supporting question randomization, answer recovery, negative marking, and auto-submit on timer expiry (`backend/app/models/quiz_session_pr14.py`, `backend/app/api/v1/quiz_sessions_pr14.py`).
- **PR #15**: Added `weakest_domain`, `strongest_domain`, `avg_seconds_per_question`, and `speed_rating` to `GET /api/v1/aptitude/analytics/my`, added `GET /api/v1/aptitude/recommendations/my`, and connected recommendations to `AptitudeWorkspacePage.tsx` (`backend/app/api/v1/aptitude.py`, `frontend/src/pages/AptitudeWorkspacePage.tsx`).
- **PR #16**: Persisted AI recommendation runs, added `GET /api/v1/ai/recommendations/history` and `POST /api/v1/ai/recommendations/feedback` (`backend/app/api/v1/ai.py`).
- **PR #17**: Scoped `RewardRedemption` idempotency keys per user and added `GET /api/v1/gamification/rewards/eligibility` & `GET /api/v1/gamification/ledger/verify` (`backend/app/api/v1/gamification_v8.py`).
- **PR #18**: Enforced `TournamentStatus.ACTIVE` and assigned-team guards, atomic conditional `UPDATE` on `PENDING` matches for concurrent result safety, and automatic `ROUND_ROBIN` completion & winner assignment (`backend/app/api/v1/tournaments.py`).
- **PR #19**: Enforced org-membership validation for cohort members and department heads, blocked cross-org cohort/private-challenge attachment to campaigns, added `DELETE /organizations/{org_id}/invitations/{invitation_id}`, and enforced `max_members` and owner-role guards in bulk onboarding (`backend/app/api/v1/org_ext.py`, `org_v11.py`, `org_v24.py`).
- **PR #20**: Expanded Playwright E2E regression (`frontend/e2e/questarena.spec.ts`) with session persistence and multi-arena checks, added `backend/tests/test_fullstack_regression_pr20.py`, and ran full-stack verification.

## [v2.40.0] - 10-PR Batch #1 (PRs #1-#10)
- **PR #1**: Enforced `RevokedToken` blocklist in `get_current_user` and added `POST /api/v1/auth/logout`.
- **PR #2**: Added live unread notification count badge and `/aptitude` nav link in `frontend/src/components/Layout.tsx`.
- **PR #3**: Enforced `AssessmentScheduleWindow` open/close bounds on challenge submissions in `backend/app/api/v1/challenges.py`.
- **PR #4**: Added AI daily quota badge and draft Approve/Reject controls in `frontend/src/pages/AIStudioPage.tsx`.
- **PR #5**: Connected Assessment Campaigns and Audit Logs in `frontend/src/pages/OrganizationsPage.tsx`.
- **PR #6**: Added Daily/Weekly/Seasonal Quests tracker and XP claim button in `frontend/src/pages/DashboardPage.tsx`.
- **PR #7**: Added Skill Divisions and Match Dispute submission form in `frontend/src/pages/TournamentsPage.tsx`.
- **PR #8**: Added Code Similarity scanner and Rubric Templates panel in `frontend/src/pages/EvaluatorWorkspacePage.tsx`.
- **PR #9**: Added Subscription Revenue and Organization Comparison BI panels in `frontend/src/pages/AdminDashboardPage.tsx`.
- **PR #10**: Synced `docs/API.md` and `docs/SECURITY.md` with all v2/v3 endpoints and token revocation architecture.

## [v2.38.0] - Phase 38 & 41 Business Intelligence & Testing Expansion
- Added subscription & event ticket revenue intelligence, cross-organization comparison, and user skill progression endpoints (`/api/v1/analytics/v3/*`) in `backend/app/services/bi_v38.py` and `backend/app/api/v1/bi_v38.py`.
- Added `backend/tests/test_bi_v38.py` (79 backend tests).
- Added `frontend/src/pages/pages_v41.test.tsx` testing API-connected `AnalyticsPage`, `AdminDashboardPage`, and RBAC `ProtectedRoute` enforcement (19 frontend Vitest tests).

## [v2.34.0] - Phase 33 & 34 AI Quotas, Prompt Versions, Rubric Templates & Aptitude Workspace
- Added `DesignRubricTemplate`, `AssessmentScheduleWindow`, and `AIUsageQuota` models in `backend/app/models/assessment_v34.py` and migration `0038_ai_quotas_and_rubrics_v34`.
- Added daily AI quota enforcement, prompt version auto-increment, and feedback summary in `backend/app/services/ai_quota_service.py` and `/api/v1/ai/v3/*` in `backend/app/api/v1/ai_v33.py`.
- Added `/api/v1/assessments/v3/rubrics` and `/challenges/{id}/schedule` in `backend/app/api/v1/assessments_v34.py`.
- Added dedicated `AptitudeWorkspacePage` (`/aptitude`) in `frontend/src/pages/AptitudeWorkspacePage.tsx`.
- Added `backend/tests/test_ai_and_assessments_v34.py` (78 backend tests).

## [v2.37.0] - Phase 37 Advanced Gamification Quests & Anti-Abuse
- Added `QuestDefinition` and `UserQuestProgress` models in `backend/app/models/quests_v37.py` and migration `0037_gamification_quests_v37`.
- Added cadence-aware quest progression (`daily`, `weekly`, `seasonal`), idempotent XP claims, and hourly XP velocity anti-abuse guard (`MAX_HOURLY_QUEST_XP = 2000`) in `backend/app/services/quests_v37.py`.
- Added `/api/v1/gamification/v2/quests`, `/quests/my`, `/quests/{id}/progress`, `/quests/{id}/claim`, and `/rewards/analytics` in `backend/app/api/v1/quests_v37.py`.
- Added `backend/tests/test_gamification_quests_v37.py` (77 backend tests).

## [v2.32.0] - Phase 32 Deep Frontend Engineering
- Connected Platform Challenge Conversion Funnel (`/analytics/v2/conversion-funnel`) and Platform Category Accuracy (`/analytics/v2/category-accuracy`) into `frontend/src/pages/AnalyticsPage.tsx`.
- Connected Security Posture (`/security/v2/posture`), Runtime Telemetry (`/system/metrics`), and Dead-Letter Queue status (`/jobs/admin/dead-letter`) into `frontend/src/pages/AdminDashboardPage.tsx`.
- Connected Recent Completed Match History (`/tournaments/v2/matches/history`) into `frontend/src/pages/TournamentsPage.tsx`.

## [v2.31.0] - Phase 31 Deep Backend Engineering
- Added `IdempotencyRecord`, `BackgroundJob`, and `RevokedToken` models in `backend/app/models/idempotency.py` and migration `0036_deep_backend_v31`.
- Added atomic request idempotency helper (`check_or_store_idempotency`) in `backend/app/core/idempotency.py` with payload-mismatch conflict detection.
- Added durable background job queue with exponential backoff retries and dead-letter handling in `backend/app/services/job_runner.py` and `/api/v1/jobs/*` in `backend/app/api/v1/jobs_v31.py`.
- Added `backend/tests/test_deep_backend_v31.py` (75 backend tests).

## [v2.30.0] - Phase 30 Product Audit & Documentation Expansion
- Audited all 13 product domains in `docs/PRODUCT_AUDIT_MATRIX.md` against actual backend, frontend, database, and test implementations.
- Added `docs/DEPLOYMENT.md` (documenting local Windows/Linux non-Docker setup, Docker Desktop + WSL2 requirements, and production hardening) and `docs/CONTRIBUTING.md`.
- Updated `.gitignore` to exclude Playwright `test-results/` and `playwright-report/` artifacts.

## [v2.28.0] - Phase 28 & 29 Documentation & Release Readiness Verification
- Updated `README.md` with current architecture (`0001 -> 0035` Alembic migrations, `repositories/`, `core/events.py`, `core/logging.py`, `core/cache.py`, `core/security_audit.py`, and Playwright E2E test execution).
- Completed full end-to-end verification across Ruff, Alembic migrations (`0035_perf_indexes_v27`), backend Pytest, frontend Vitest, TypeScript/Vite production build, and live Playwright E2E.

## [v2.27.0] - Phase 27 Performance & Scalability
- Added Alembic migration `0035_perf_indexes_v27` introducing 5 composite/ranking indexes on `submissions`, `notifications`, `xp_transactions`, and `users`.
- Added thread-safe `TTLCache` and `cache_aside` helper with hit/miss telemetry in `backend/app/core/cache.py`.
- Added route-level `React.lazy` + `Suspense` code splitting in `frontend/src/App.tsx` reducing main bundle size.
- Added `backend/tests/test_performance_v27.py` benchmarking cache hits and indexed leaderboard queries (75 backend tests).

## [v2.26.0] - Phase 26 Security & Abuse Prevention
- Added upload validation (`validate_upload_metadata`), SSRF URL guard (`validate_safe_external_url`), and secret pattern scanner (`scan_text_for_secrets`) in `backend/app/core/security_audit.py`.
- Added `/api/v1/security/v2/validate-upload`, `/validate-webhook-url`, and admin-only `/posture` in `backend/app/api/v1/security_v26.py`.
- Added `backend/tests/test_security_v26.py` covering path traversal, SVG XSS rejection, SSRF metadata blocking, secret detection, and security posture RBAC (73 backend tests).

## [v2.25.0] - Phase 25 Advanced Analytics & Data Intelligence
- Added `compute_challenge_conversion_funnel`, `compute_participant_retention`, `compute_xp_economy_report`, and `compute_category_accuracy` in `backend/app/services/analytics_v25.py`.
- Added `/api/v1/analytics/v2/conversion-funnel`, `/category-accuracy`, `/retention`, `/xp-economy`, and `/export/platform.csv` in `backend/app/api/v1/analytics_v25.py`.
- Added `backend/tests/test_analytics_v25.py` (70 backend tests).

## [v2.24.0] - Phase 24 Organization & Enterprise Expansion
- Added `AssessmentCampaign`, `OrganizationTenantConfig`, and `OrganizationAuditLog` models in `backend/app/models/org_v24.py` and migration `0034_org_enterprise_v24`.
- Added `/api/v1/organizations/v2/{org_id}/bulk-onboard`, `/campaigns`, `/config`, `/audit-logs`, and `/export.csv` with strict tenant isolation in `backend/app/api/v1/org_v24.py`.
- Added `backend/tests/test_org_enterprise_v24.py` verifying bulk onboarding, campaigns, tenant config, audit logs, CSV export, and cross-organization isolation (69 backend tests).

## [v2.23.0] - Phase 23 Tournament & Competitive Gaming
- Added `TournamentDivision`, `MatchSchedule`, and `MatchDispute` models in `backend/app/models/tournament_v23.py` and migration `0033_tournaments_v23`.
- Added `/api/v1/tournaments/v2/{id}/divisions`, `/matches/{match_id}/schedule`, `/matches/{match_id}/disputes`, `/{id}/disputes`, `/disputes/{id}/resolve` (transactional winner override), and `/matches/history` in `backend/app/api/v1/tournaments_v23.py`.
- Added `backend/tests/test_tournaments_v23.py` (68 backend tests).

## [v2.22.0] - Phase 22 Advanced Coding & Assessment Engines
- Added multi-language sandbox profile registry (`python`, `javascript`, `typescript`, `cpp`, `java`, `go`, `rust`) and pre-flight static safety check (`scan_submission_safety`) in `backend/app/services/sandbox_registry.py`.
- Added 4-token shingle Jaccard plagiarism/similarity detector (`compute_code_similarity`, `check_challenge_similarity`) in `backend/app/services/plagiarism_service.py`.
- Added `/api/v1/assessments/v2/languages`, `/safety-check`, `/submissions/{id}/similarity`, `/quiz/{challenge_id}/item-analysis`, and `/evaluators/performance` in `backend/app/api/v1/assessments_v22.py`.
- Added `backend/tests/test_assessments_v22.py` (66 backend tests).

## [v2.21.0] - Phase 21 Advanced AI Engine
- Added `AIGeneratedDraft`, `AIModelConfig`, and `AIEvaluationCase` models in `backend/app/models/ai_v21.py` and migration `0032_ai_engine_v21`.
- Added prompt-injection sanitization (`sanitize_prompt_input`), structured draft generation & automated quality scoring (`generate_structured_draft`, `validate_generated_draft`), provider health checks (`get_provider_health`), and benchmark evaluation runner (`run_evaluation_suite`) in `backend/app/services/ai_governance.py`.
- Added `/api/v1/ai/v2/providers/health`, `/drafts/generate`, `/drafts`, `/drafts/{id}/review` (organizer approval materializing live `Challenge` records), `/models`, `/cost-summary`, `/evaluations`, and `/evaluations/run` in `backend/app/api/v1/ai_v21.py`.
- Integrated AI provider health indicator and AI Challenge & Quiz Draft Generator into `frontend/src/pages/AIStudioPage.tsx`.
- Added `backend/tests/test_ai_governance_v21.py` (64 backend tests).

## [v2.20.0] - Phase 20 Complete Frontend Experience
- Upgraded `frontend/src/api/client.ts` with typed `ApiError`, automatic single-flight `401` refresh-token rotation + retry, and TTL GET caching (`getCachedRequest`, `invalidateCachePrefix`).
- Added global accessible `ToastProvider` and `useToast()` hook in `frontend/src/context/ToastContext.tsx`.
- Added reusable `useApiQuery` and `useDebounce` hooks in `frontend/src/hooks/useApiQuery.ts`.
- Added accessible `Modal` (`frontend/src/components/ui/Modal.tsx`), `Pagination` (`frontend/src/components/ui/Pagination.tsx`), role-aware `ProtectedRoute` (`allowedRoles` in `frontend/src/components/ProtectedRoute.tsx`), and `NotFoundPage` (`frontend/src/pages/NotFoundPage.tsx`) wrapped in `ErrorBoundary` in `frontend/src/App.tsx`.
- Added `frontend/src/api/client.test.ts` and expanded `frontend/src/components/ui/ui.test.tsx` (16 frontend Vitest tests).

## [v2.19.0] - Phase 19 Complete Backend Architecture
- Added `transactional(db)` context manager in `backend/app/core/database.py` for explicit commit/rollback unit-of-work boundaries.
- Added structured JSON logging (`StructuredJsonFormatter`, `configure_logging`, `get_logger`, `request_id_ctx`) and rolling HTTP telemetry (`MetricsCollector`) in `backend/app/core/logging.py`, integrated into `backend/app/main.py`.
- Added typed domain event dispatcher (`EventBus`, `event_bus`, `ChallengeSubmittedEvent`, `TournamentMatchCompletedEvent`, `UserLeveledUpEvent`, `OrganizationMemberJoinedEvent`, `SubscriptionChangedEvent`) in `backend/app/core/events.py`.
- Added `SortParams`, `apply_sorting`, and `paginate_list` in `backend/app/core/responses.py`.
- Added generic `BaseRepository` and domain repositories (`UserRepository`, `ChallengeRepository`, `SubmissionRepository`, `TournamentRepository`, `OrganizationRepository`, `NotificationRepository`) in `backend/app/repositories/`.
- Added `/api/v1/system/health/live`, `/api/v1/system/health/ready`, and admin-only `/api/v1/system/metrics` in `backend/app/api/v1/system_v19.py`.
- Added `backend/tests/test_backend_architecture_v19.py` (4 new tests).

## [v2.18.0] - Phase 18 Full-Stack Runtime Verification
- Added `worker` Celery service (`celery -A app.workers.celery_app worker --loglevel=info`) to `docker-compose.yml` (Note: Docker CLI is not installed on the local Windows host, so Docker Compose startup remains unexecuted locally).
- Updated `CORS_ORIGINS` in `backend/app/core/config.py` to include `http://127.0.0.1:5173` and `http://127.0.0.1:3000` alongside `localhost` origins.
- Added accessible `htmlFor`/`id` label bindings in `frontend/src/pages/RegisterPage.tsx`.
- Configured `frontend/playwright.config.ts` (`channel: process.env.PLAYWRIGHT_CHANNEL || "chrome"`) and expanded `frontend/e2e/questarena.spec.ts` to verify full-stack registration, Daily Check-In, Challenge Arena, Leaderboard & XP Reward Store, Tournaments, Organizations, Notifications/Direct Messages, and Billing against live FastAPI (`127.0.0.1:8000`) and Vite (`127.0.0.1:5173`) servers (2 Playwright E2E tests passing).

## [Unreleased] - Phase 17 Advanced Testing & Reliability
- Added duplicate tournament match result guard (`409 Conflict`) in `backend/app/api/v1/tournaments.py`.
- Added `backend/tests/test_reliability_and_failure_modes_v17.py` covering AI provider failure fallback, local sandbox timeout (`124`), Stripe webhook HMAC signature verification, XP idempotency, and duplicate match result protection (58 backend tests passing).
- Expanded `frontend/src/pages/pages.test.tsx` (10 frontend Vitest tests passing).

## [v2.17.0] - Phase 16 Administration & Security
- Added `/api/v1/admin/security/events` (audit feed + failed-login burst abuse detection), `/moderation/challenges/{id}/archive`, `/moderation/organizations/{id}/verify`, `/moderation/users/{id}/role`, and `/health/operational` in `backend/app/api/v1/admin_security_v16.py`.
- Integrated Operational Health & Security Events/Abuse Alerts into `frontend/src/pages/AdminDashboardPage.tsx`.
- Added `backend/tests/test_admin_security_v16.py` (54 backend tests passing).

## [v2.16.0] - Phase 15 Notifications & Communication
- Added `DirectMessage` and `ScheduledReminder` models in `backend/app/models/messaging.py` and migration `0031_direct_messages_reminders`.
- Added `/api/v1/communications/messages`, `/messages/inbox`, `/messages/{id}/read`, `/reminders`, `/reminders/my`, and `/reminders/dispatch` in `backend/app/api/v1/communications_v15.py`.
- Integrated Direct Messaging compose & inbox into `frontend/src/pages/NotificationsPage.tsx`.
- Added `backend/tests/test_communications_v15.py` (53 backend tests passing).

## [v2.15.0] - Phase 14 Monetization & Business Features
- Added `PaidEvent` and `PaidEventTicket` models in `backend/app/models/billing_v14.py` and migration `0030_paid_events`.
- Added tier entitlement enforcement (`TIER_ENTITLEMENTS`, `get_user_entitlements`, `require_entitlement`) in `backend/app/services/entitlements.py`.
- Added `/api/v1/billing/entitlements/my`, `/premium-analytics`, `/paid-events`, and `/paid-events/{id}/purchase` (idempotent ticket checkout) in `backend/app/api/v1/billing_v14.py`.
- Integrated Hosted Paid Events & Ticket Checkout into `frontend/src/pages/BillingPage.tsx`.
- Added `backend/tests/test_billing_monetization_v14.py` (52 backend tests passing).

## [v2.14.0] - Phase 13 Portfolio & Certificates
- Added `PortfolioProfile` model and migration `0029_portfolio_settings`.
- Added `/api/v1/portfolio/settings` (`GET`/`PUT`) and `/api/v1/portfolio/public/{username}` with privacy enforcement, GitHub profile integration, skills, and verified challenge/tournament history in `backend/app/api/v1/portfolio_v13.py`.
- Upgraded `frontend/src/pages/PortfolioPage.tsx` with portfolio visibility/GitHub settings and certificate verification lookup.
- Added `backend/tests/test_portfolio_v13.py` (51 backend tests passing).

## [v2.13.0] - Phase 12 Analytics & Leaderboards
- Added `/api/v1/analytics/leaderboards/period` (`weekly` / `monthly`), `/platform/trends`, `/user/speed-accuracy`, and `/export/report.json` in `backend/app/api/v1/analytics_v12.py`.
- Upgraded `frontend/src/pages/AnalyticsPage.tsx` with Speed & Accuracy metrics and Weekly Top XP Earners.
- Added `backend/tests/test_analytics_leaderboards_v12.py` (50 backend tests passing).

## [v2.12.0] - Phase 11 Organization Portal
- Added `OrganizationDepartment` and `OrganizationInvitation` models in `backend/app/models/org_v11.py` and migration `0028_org_departments_invites`.
- Added `/api/v1/organizations/{id}/departments`, `/invitations`, `/invitations/accept`, `/leaderboard`, and `/monitoring` with strict tenant isolation in `backend/app/api/v1/org_v11.py`.
- Upgraded `frontend/src/pages/OrganizationsPage.tsx` with Departments, Member Email Invitations, and Organization Rankings.
- Added `backend/tests/test_org_portal_v11.py` (49 backend tests passing).

## [v2.11.0] - Phase 10 Team Collaboration
- Added `TeamJoinRequest` model and migration `0027_team_join_requests`.
- Added `/api/v1/teams/leaderboard`, `/teams/{id}/join-requests`, `/join-requests/{req_id}/review`, and `/teams/{id}/performance` in `backend/app/api/v1/teams_v10.py`.
- Upgraded `frontend/src/pages/TeamsPage.tsx` with Squad Leaderboard and Captain Join Request approval queue.
- Added `backend/tests/test_teams_collab_v10.py` (48 backend tests passing).

## [v2.10.0] - Phase 9 Tournament Engine
- Added `/api/v1/tournaments/{id}/league-table`, `/analytics`, and `/distribute-prizes` (idempotent XP payout) in `backend/app/api/v1/tournaments_v9.py`.
- Upgraded `frontend/src/pages/TournamentsPage.tsx` with tournament completion analytics and League Standings table.
- Added `backend/tests/test_tournaments_v9.py` (47 backend tests passing).

## [v2.9.0] - Phase 8 Gamification & Rewards
- Added `RewardCatalogItem`, `RewardRedemption`, and `RewardRule` models in `backend/app/models/rewards_v2.py` and migration `0026_gamification_rewards_v2`.
- Added `/api/v1/gamification/rewards/catalog`, `/rewards/{id}/redeem` (idempotent XP spend), `/rewards/history`, and `/rules` endpoints in `backend/app/api/v1/gamification_v8.py`.
- Integrated XP Reward Store into `frontend/src/pages/LeaderboardPage.tsx`.
- Added `backend/tests/test_gamification_rewards_v8.py` (46 backend tests passing).

## [v2.8.0] - Phase 7 Advanced AI Intelligence Engine
- Added `/api/v1/ai/code-review` (AST quality + verified execution diagnostics without score fabrication), `/api/v1/ai/organizations/{org_id}/intelligence` (org-scoped performance & skill distribution), and `/api/v1/ai/usage/analytics` in `backend/app/api/v1/ai_v7.py`.
- Upgraded `frontend/src/pages/AIStudioPage.tsx` with AST + AI Code Review and AI Usage Analytics counter.
- Added `backend/tests/test_ai_intelligence_v7.py` (45 backend tests passing).

## [v2.7.0] - Phase 6 Design Assessment Engine
- Added `DesignSubmissionAsset`, `DesignEvaluatorAssignment`, and `DesignRevisionRequest` models in `backend/app/models/design_v2.py` and migration `0025_design_engine_v2`.
- Added `/api/v1/designs/submissions/{id}/assets`, `/assign`, `/assignments/my`, `/revision-request`, and `/reviews` endpoints in `backend/app/api/v1/design_engine.py` with MIME allowlist (`PNG/JPEG/WEBP/SVG/PDF`) and 15 MB size limits.
- Upgraded `frontend/src/pages/EvaluatorWorkspacePage.tsx` with asset version viewer, revision request form, and assigned reviews list.
- Added `backend/tests/test_design_engine_v6.py` (44 backend tests passing).

## [v2.6.0] - Phase 5 Quiz & Aptitude Intelligence
- Added `AptitudePracticeSession` model and migration `0024_aptitude_sessions`.
- Added `backend/app/services/aptitude_engine.py` with 5 reasoning domains (`numerical`, `logical`, `verbal`, `analytical`, `data_interpretation`), randomized question sampling, and adaptive difficulty progression.
- Added `/api/v1/aptitude/domains`, `/practice/start`, `/practice/{id}/submit`, and `/analytics/my` in `backend/app/api/v1/aptitude.py`.
- Integrated interactive Adaptive Aptitude Practice sprint into `frontend/src/pages/QuestionBankPage.tsx`.
- Added `backend/tests/test_aptitude_intelligence_v5.py` (43 backend tests passing).

## [v2.5.0] - Phase 4 Coding Execution Engine
- Added `LANGUAGE_REGISTRY` and hidden test-case redaction (`[hidden]`) in `backend/app/services/coding_sandbox.py`.
- Added `/api/v1/coding/languages`, `/providers/health`, `/jobs/my`, and `/jobs/{job_id}/retry` in `backend/app/api/v1/coding_engine.py`.
- Upgraded `frontend/src/pages/PlaygroundPage.tsx` with language selector, provider health badge, and execution job retry UI.
- Added `backend/tests/test_coding_engine_v4.py` (42 backend tests passing).

## [v2.4.0] - Phase 3 Advanced Challenge Platform
- Added `ChallengeTemplate`, `ChallengeVersion`, and `ChallengePrerequisite` models in `backend/app/models/challenge_v3.py` and migration `0023_challenge_v3`.
- Added `/api/v1/challenges/templates`, `/instantiate`, `/versions`, and `/prerequisites` endpoints in `backend/app/api/v1/challenge_v3.py`.
- Upgraded `frontend/src/pages/OrganizerDashboardPage.tsx` with challenge template authoring, one-click quest instantiation, and version snapshots.
- Added `backend/tests/test_challenge_platform_v3.py` (41 backend tests passing).

## [v2.3.0] - Phase 2 Authentication & Identity
- Added `EmailVerificationToken`, `PasswordResetToken`, `UserMFA`, `LoginHistory`, and `users.email_verified` in `backend/app/models/auth_ext.py` and migration `0022_auth_identity_v2`.
- Added `/api/v1/auth/verify-email/*`, `/api/v1/auth/password-reset/*`, `/api/v1/auth/mfa/*`, and `/api/v1/auth/login-history` in `backend/app/api/v1/auth_identity.py`.
- Updated `backend/app/api/v1/auth.py` to record persistent `LoginHistory` entries on successful and failed logins.
- Integrated email verification, TOTP MFA setup/toggle, and login history UI into `frontend/src/pages/SettingsPage.tsx`.
- Added `backend/tests/test_auth_identity_v2.py` (40 backend tests passing).

## [v2.2.0] - Phase 1 Foundation & 15K Milestone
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
