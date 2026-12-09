# QuestArena Gamification Engine

## Immutable XP Ledger & Idempotency
- Every XP award is recorded in `xp_transactions` via `award_xp()` in `backend/app/services/gamification_service.py`.
- `reference_key` is unique per award reason/entity (e.g., `checkin:<user_id>:<YYYY-MM-DD>`, `referral:<invite_id>:referrer:<user_id>`) so duplicate requests never double-credit XP.
- User level is computed directly from cumulative `xp` (`1 + xp // 500`).

## Daily Check-Ins & Streaks
- `POST /api/v1/rewards/daily-checkin` awards `min(100, 25 + streak_days * 5)` XP once per UTC calendar day (`daily_checkins`).
- `GET /api/v1/rewards/summary` returns today's check-in status, streak, total check-ins, active referral code, and redeemed referral count.

## Referrals
- `GET /api/v1/rewards/referral-code` generates or returns an unredeemed `REF-...` code.
- `POST /api/v1/rewards/redeem-referral` prevents self-redemption and duplicate redemption, awarding `bonus_xp` to both referrer and referee.

## Badges, Quests & Seasons
- `app/services/achievement_rules.py` evaluates badge unlock thresholds.
- `daily_quests` and `user_daily_quests` track daily objective completion.
- `competitive_seasons` and `season_standings` track seasonal rankings and tiers, alongside ELO ratings (`app/services/elo_service.py`).
