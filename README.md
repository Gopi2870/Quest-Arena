# QuestArena

**QuestArena** is a full-stack competitive skill, assessment, tournament, and AI intelligence platform built with **FastAPI**, **PostgreSQL / SQLAlchemy 2.0**, **Alembic**, and **React + TypeScript + Tailwind CSS**.

## Core Capabilities

- **Authentication & RBAC**: JWT access & refresh tokens, bcrypt password hashing, role-based access (`user`, `reviewer`, `org_admin`, `admin`).
- **4-Category Challenge Engine**: Create, discover, filter, enroll, and submit to **Coding**, **Quiz**, **Aptitude**, and **Design** challenges.
- **Assessment Engines**:
  - **Coding Sandbox**: Pluggable execution providers (`local` isolated Python subprocess, `mock` test adapter, `piston`, `judge0`).
  - **Quiz & Aptitude Auto-Grader**: Timed assessments supporting single-choice, multi-select, numeric answers, and negative marking.
  - **Design Evaluation Engine**: Rubric-based reviewer scoring with aggregated scores and feedback.
- **Gamification System**: Idempotent XP transaction engine (preventing duplicate XP awards), automatic leveling, streaks, unlockable badges, and live leaderboards.
- **Teams & Tournament Engine**: Invite-code teams, single-elimination & round-robin bracket generation, match reporting, and automated XP prize distribution.
- **AI Intelligence Studio**: Pluggable provider (`heuristic`, `openai`, `gemini`) for personalized challenge recommendations, AI coaching feedback, and quiz generation.
- **Organization Ecosystem**: Verified organizations, invite-only memberships, private challenges, and real-time organization analytics.
- **Business & Subscriptions**: Starter/Pro/Enterprise tiers, checkout & invoice history, and configurable billing provider (`mock`, `stripe`).

## Repository Structure

```text
Quest-Arena/
├── backend/
│   ├── alembic/                # Database migrations (0001 -> 0008)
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

# Frontend tests & production build
cd frontend
npm test
npm run build
```
