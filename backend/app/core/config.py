from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "QuestArena"
    APP_ENV: str = "development"
    DEBUG: bool = True

    SECRET_KEY: str = "dev-insecure-secret-key-change-in-production-32chars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"

    # Default to local SQLite for zero-config dev; override with PostgreSQL in .env / Docker
    DATABASE_URL: str = "sqlite:///./questarena.db"
    SYNC_DATABASE_URL: str = "sqlite:///./questarena.db"

    REDIS_URL: str = "redis://localhost:6379/0"

    # Phase 3: Coding Sandbox
    SANDBOX_PROVIDER: str = "local"  # mock | local | piston | judge0
    PISTON_API_URL: str = "https://emkc.org/api/v2/piston"
    JUDGE0_API_URL: str = "https://judge0-ce.p.rapidapi.com"
    JUDGE0_API_KEY: str = ""

    # Phase 6: AI Intelligence
    AI_PROVIDER: str = "heuristic"  # heuristic | openai | gemini
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"

    # Phase 8: Billing
    BILLING_PROVIDER: str = "mock"  # mock | stripe
    STRIPE_SECRET_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
