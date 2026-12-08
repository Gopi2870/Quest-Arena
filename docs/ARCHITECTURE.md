# QuestArena Architecture

## High-Level System Design

QuestArena follows a modular layered architecture:

1. **Presentation Layer (`frontend/`)**: React 18 + TypeScript + Vite + Tailwind CSS v4 SPA communicating with `/api/v1` via a centralized `apiRequest` client with Bearer JWT authentication.
2. **API Layer (`backend/app/api/v1/`)**: FastAPI routers grouped by domain (`auth`, `challenges`, `assessments`, `gamification`, `tournaments`, `ai`, `organizations`, `billing`).
3. **Domain & Service Layer (`backend/app/services/`)**:
   - `coding_sandbox.py`: Strategy pattern (`MockSandboxProvider`, `LocalPythonSandboxProvider`, `PistonSandboxProvider`, `Judge0SandboxProvider`).
   - `quiz_engine.py`: Deterministic auto-grading for single, multi-select, and numeric questions with optional negative marking.
   - `gamification_service.py`: Idempotent XP ledger (`XPTransaction.reference_key` unique constraint) preventing duplicate XP awards.
   - `ai_service.py`: Pluggable LLM/heuristic provider (`openai`, `gemini`, `heuristic`).
4. **Persistence Layer (`backend/app/models/` & `backend/alembic/`)**: SQLAlchemy 2.0 declarative models with 8 versioned Alembic migrations (`0001_foundation` through `0008_business_billing`) targeting PostgreSQL in production and SQLite for zero-config local testing.

## Security & Access Control

- Passwords hashed with `bcrypt`.
- Stateless JWT access and refresh tokens signed with `SECRET_KEY` (`HS256`).
- RBAC enforcement via `require_roles(...)` and per-resource ownership/membership checks (e.g., organization private challenges, tournament creator match reporting, design reviewer authorization).
- `.env` files are excluded from version control via `.gitignore`.
