# QuestArena Database Schema & Migrations

## Migration History (Alembic)
QuestArena maintains 21 sequential Alembic revisions in `backend/alembic/versions/`:
1. `0001_foundation` – `users` table and core RBAC fields
2. `0002_challenges` – `challenges`, `challenge_registrations`, `submissions`, `test_cases`, `quiz_questions`
3. `0003_design_reviews` – `design_reviews` rubric evaluations
4. `0004_gamification` – `xp_transactions`, `badges`, `user_badges`
5. `0005_tournaments` – `teams`, `team_members`, `tournaments`, `tournament_entries`, `tournament_matches`
6. `0006_ai_intelligence` – `ai_logs`
7. `0007_organizations` – `organizations`, `organization_members`
8. `0008_business_billing` – `subscription_plans`, `subscriptions`, `invoices`
9. `0009_audit_notif_auth_ext` – `audit_logs`, `notifications`, `notification_preferences`, `user_sessions`, `user_api_keys`
10. `0010_challenges_v2` – `challenge_bookmarks`, `challenge_comments`, `challenge_tags`, `execution_jobs`
11. `0011_advanced_ai_ml` – `ai_prompts`, `ai_conversations`, `ai_messages`, `skill_snapshots`, `ai_recommendations`
12. `0012_gamif_tourn_v2` – `daily_quests`, `user_daily_quests`, `team_invitations`, `team_messages`, `tournament_groups`, `tournament_standings`
13. `0013_certs_flags` – `certificates`, `feature_flags`, `moderation_reports`
14. `0014_webhooks` – `outbound_webhooks`, `webhook_deliveries`
15. `0015_cohorts_promos` – `organization_cohorts`, `cohort_members`, `organization_announcements`, `promo_codes`, `payment_webhook_events`
16. `0016_match_qbank` – `matchmaking_tickets`, `elo_ratings`, `question_bank_items`
17. `0017_seasons_solutions` – `competitive_seasons`, `season_standings`, `editorial_solutions`, `solution_votes`
18. `0018_study_rooms` – `study_rooms`, `study_room_members`, `study_room_notes`
19. `0019_mentorship` – `mentor_profiles`, `mentorship_sessions`
20. `0020_snippets` – `code_snippets`
21. `0021_rewards_referrals` – `daily_checkins`, `referral_invites`
