# QuestArena

**QuestArena** is a full-stack competitive skill, assessment, tournament, and AI intelligence platform built with **FastAPI**, **PostgreSQL / SQLAlchemy 2.0**, **Alembic**, and **React + TypeScript + Tailwind CSS**.

## Core Capabilities

- **Authentication & RBAC**: JWT access & refresh tokens, bcrypt password hashing, role-based access (`user`, `reviewer`, `org_admin`, `admin`).
- **4-Category Challenge Engine**: Create, discover, filter, enroll, and submit to **Coding**, **Quiz**, **Aptitude**, and **Design** challenges.
- **Assessment Engines**:
  - **Coding Sandbox**: Pluggable execution providers (`local` isolated Python subprocess, `mock` test adapter, `piston`, `judge0`) with multi-language resource limits (`python`, `javascript`, `typescript`, `cpp`, `java`, `go`, `rust`), pre-flight safety checks, and 4-token shingle code similarity detection.
  - **Quiz & Aptitude Auto-Grader**: Timed assessments supporting single-choice, multi-select, numeric answers, negative marking, and per-question item analysis.
  - **Design Evaluation Engine**: Rubric-based reviewer scoring, asset versions, revision requests, and evaluator throughput metrics.
- **Gamification System**: Idempotent XP transaction engine, automatic leveling, streaks, daily check-ins, referrals, reward catalog, and live leaderboards.
- **Teams & Tournament Engine**: Invite-code teams, join requests, single-elimination & round-robin brackets, skill-tiered divisions, match scheduling, dispute resolution, and automated XP prize distribution.
- **AI Intelligence Studio**: Pluggable provider (`heuristic`, `openai`, `gemini`) with prompt-injection sanitization, AI challenge/quiz draft generation & organizer approval workflow, model cost governance, evaluation benchmarks, and graceful offline fallback.
- **Organization Ecosystem**: Verified organizations, departments, cohorts, bulk onboarding, assessment campaigns, tenant configuration, tenant-isolated audit logs, and CSV exports.
- **Business & Subscriptions**: Starter/Pro/Enterprise tiers, entitlement enforcement, hosted paid events & tickets, checkout & invoice history, and webhook HMAC verification.
- **Observability & Security**: Structured JSON logging with `X-Request-ID`, rolling route metrics (`/api/v1/system/metrics`), liveness/readiness probes (`/api/v1/system/health/live|ready`), TTL cache layer, upload allowlists, and SSRF guards.

## Repository Structure

```text
Quest-Arena/
├── backend/
│   ├── alembic/                # Database migrations (0001 -> 0035)
│   ├── app/
│   │   ├── api/v1/             # Modular FastAPI routers
│   │   ├── core/               # Config, DB session, JWT & RBAC security
│   │   ├── models/             # SQLAlchemy 2.0 ORM models
│   │   ├── schemas/            # Pydantic v2 request/response schemas
│   │   └── services/           # Sandbox, quiz, gamification, and AI engines
│   ├── tests/                  # Automated unit & E2E integration tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/                # Typed API client
│   │   ├── components/         # App shell & layout
│   │   ├── context/            # AuthContext
│   │   └── pages/              # Dashboard, Challenges, Leaderboard, Teams, Tournaments, AI Studio, Orgs, Billing
│   ├── Dockerfile
│   └── package.json
├── docs/
│   ├── ARCHITECTURE.md
│   └── API.md
├── docker-compose.yml
└── .env.example
```

## Quick Start (Docker Compose)

1. Copy the example environment file:
   ```bash
   cp .env.example .env
   ```
2. Start PostgreSQL, Redis, Backend, and Frontend:
   ```bash
   docker compose up --build
   ```
3. Access:
   - Frontend: `http://localhost:5173`
   - Backend API Docs (Swagger): `http://localhost:8000/docs`

## Local Development Setup

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Running Tests & Quality Checks

```bash
# Backend tests & linter
cd backend
pytest -v
ruff check app tests

# Frontend tests, production build, & E2E (Playwright)
cd frontend
npm test
npm run build
.\node_modules\.bin\playwright.cmd test   # With backend :8000 and Vite :5173 running
```
