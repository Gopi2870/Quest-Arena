# QuestArena Deployment Guide

## 1. Local Development Environment (Without Docker)
When Docker Desktop / Docker CLI is not installed on the host:
1. **Backend (FastAPI + SQLite/PostgreSQL)**:
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\alembic.exe upgrade head
   .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
   ```
2. **Frontend (React + Vite)**:
   ```powershell
   cd frontend
   npm install
   npm run dev -- --host 127.0.0.1 --port 5173
   ```

## 2. Containerized Deployment (Docker Compose)
Requires **Docker Desktop** (with WSL2 backend on Windows) providing `docker` and `docker compose`:
1. Copy environment template: `cp .env.example .env`
2. Build and start all services (`postgres`, `redis`, `backend`, `worker`, `frontend`):
   ```bash
   docker compose config
   docker compose up --build -d
   docker compose ps
   ```
3. Verify health endpoints:
   - `GET http://localhost:8000/health`
   - `GET http://localhost:8000/api/v1/system/health/live`
   - `GET http://localhost:8000/api/v1/system/health/ready`
   - Frontend at `http://localhost:5173`

## 3. Production Hardening Checklist
- Set a strong `SECRET_KEY` (at least 32 random bytes).
- Configure explicit `CORS_ORIGINS` (never `*`).
- Use PostgreSQL (`DATABASE_URL` / `SYNC_DATABASE_URL`) and Redis (`REDIS_URL`) for Celery workers and distributed rate limiting.
- Run `alembic upgrade head` before starting application workers.
