from fastapi import APIRouter

from app.api.v1 import assessments, auth, challenges, gamification

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(challenges.router)
api_router.include_router(assessments.router)
api_router.include_router(gamification.router)
