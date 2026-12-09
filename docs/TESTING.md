# QuestArena Testing & Verification Guide

## Backend Linting (Ruff)
```powershell
backend\.venv\Scripts\ruff.exe check backend/app backend/tests
```

## Database Migrations (Alembic)
```powershell
cd backend
$env:SYNC_DATABASE_URL="sqlite:///./test_mig.db"
.\.venv\Scripts\alembic.exe upgrade head
Remove-Item -Force test_mig.db
```

## Backend Test Suite (Pytest)
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
Tests use an isolated temporary SQLite database fixture per test module/run and FastAPI `ASGITransport` via `httpx.AsyncClient`.

## Frontend Unit & Component Tests (Vitest)
```powershell
npm --prefix frontend test
```

## Frontend Type Check & Production Build
```powershell
npm --prefix frontend run build
```

## End-to-End Tests (Playwright)
Configured in `frontend/playwright.config.ts` with specs in `frontend/e2e/questarena.spec.ts`.
