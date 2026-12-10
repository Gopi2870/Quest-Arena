import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, metrics_collector, request_id_ctx
from app.services.seed_service import ensure_seed_data

settings = get_settings()
configure_logging()

OPENAPI_TAGS = [
    {"name": "System", "description": "Health and operational readiness checks"},
    {"name": "Authentication", "description": "JWT login, registration, token refresh, and session management"},
    {"name": "Challenges", "description": "Coding, quiz, aptitude, and design challenge management"},
    {"name": "Assessments", "description": "Sandbox execution, quiz/aptitude scoring, and design submissions"},
    {"name": "AI", "description": "AI mentor, adaptive recommendations, and skill intelligence"},
    {"name": "Gamification", "description": "XP ledger, streaks, badges, and leaderboards"},
    {"name": "Rewards", "description": "Daily check-ins and referral invite rewards"},
    {"name": "Tournaments", "description": "Brackets, teams, matchmaking, and competitive seasons"},
    {"name": "Organizations", "description": "Organization portals, cohorts, announcements, and private events"},
    {"name": "Billing", "description": "Subscriptions, invoices, promo codes, and webhook processing"},
]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db = SessionLocal()
    try:
        ensure_seed_data(db)
    except Exception:
        pass
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="QuestArena - Real-Time Competitive Skill & Tournament Arena",
    openapi_tags=OPENAPI_TAGS,
    lifespan=lifespan,
)

register_exception_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_and_tracing_headers(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = request_id
    token = request_id_ctx.set(request_id)
    started = time.perf_counter()
    try:
        response = await call_next(request)
    finally:
        request_id_ctx.reset(token)
    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    metrics_collector.record(request.method, request.url.path, response.status_code, elapsed_ms)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time-Ms"] = str(elapsed_ms)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    if request.url.path.startswith("/api/v1/auth"):
        response.headers["Cache-Control"] = "no-store"
    return response

app.include_router(api_router, prefix="/api/v1")


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "ok", "app": settings.APP_NAME, "version": "1.0.0"}
