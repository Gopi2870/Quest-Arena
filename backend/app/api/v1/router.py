from fastapi import APIRouter

from app.api.v1 import (
    ai,
    assessments,
    auth,
    billing,
    challenges,
    gamification,
    organizations,
    realtime,
    tournaments,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(challenges.router)
api_router.include_router(assessments.router)
api_router.include_router(gamification.router)
api_router.include_router(tournaments.router)
api_router.include_router(ai.router)
api_router.include_router(organizations.router)
api_router.include_router(billing.router)
api_router.include_router(realtime.router)
