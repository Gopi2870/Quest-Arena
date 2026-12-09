# QuestArena Tournament & Matchmaking Engine

## Tournaments & Brackets
Implemented in `backend/app/api/v1/tournaments.py` and `backend/app/models/tournament.py`:
- Create public or private tournaments with individual or team entries.
- Generate single-elimination brackets (`tournament_matches`), advance winners transactionally, and track group standings (`tournament_groups`, `tournament_standings`).

## Squads & Collaboration
- Teams (`teams`, `team_members`) support captaincy, member invitations (`team_invitations`), and real-time squad chat (`team_messages`).

## Matchmaking & Competitive Seasons
- `app/api/v1/matchmaking.py` & `app/services/elo_service.py`: Queue tickets (`matchmaking_tickets`) and skill-based ELO updates (`elo_ratings`).
- `app/api/v1/seasons.py`: Seasonal leaderboards (`competitive_seasons`, `season_standings`) with tier progression.
