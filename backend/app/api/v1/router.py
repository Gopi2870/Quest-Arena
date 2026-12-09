from fastapi import APIRouter

from app.api.v1 import (
    admin,
    ai,
    ai_advanced,
    analytics,
    assessments,
    auth,
    billing,
    challenge_ext,
    challenges,
    evaluator,
    gamification,
    matchmaking,
    mentorship,
    notifications,
    org_ext,
    organizations,
    portfolio,
    question_bank,
    realtime,
    seasons,
    snippets,
    solutions,
    study_rooms,
    tournaments,
    users,
    webhooks,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(admin.router)
api_router.include_router(portfolio.router)
api_router.include_router(analytics.router)
api_router.include_router(webhooks.router)
api_router.include_router(matchmaking.router)
api_router.include_router(question_bank.router)
api_router.include_router(seasons.router)
api_router.include_router(solutions.router)
api_router.include_router(study_rooms.router)
api_router.include_router(mentorship.router)
api_router.include_router(snippets.router)
api_router.include_router(notifications.router)
api_router.include_router(challenges.router)
api_router.include_router(challenge_ext.router)
api_router.include_router(evaluator.router)
api_router.include_router(assessments.router)
api_router.include_router(gamification.router)
api_router.include_router(tournaments.router)
api_router.include_router(ai.router)
api_router.include_router(ai_advanced.router)
api_router.include_router(organizations.router)
api_router.include_router(org_ext.router)
api_router.include_router(billing.router)
api_router.include_router(realtime.router)
