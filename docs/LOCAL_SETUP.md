# QuestArena Local Setup Guide

## Prerequisites
- Python 3.12+ (verified on Python 3.14.3 in `backend/.venv`)
- Node.js 20+ and npm
- Optional: Docker & Docker Compose for PostgreSQL + Redis + Celery

## 1. Environment Variables
Copy `.env.example` to `.env` and adjust values for your environment. By default, QuestArena runs zero-config with SQLite (`sqlite:///./questarena.db`) and local adapters (`SANDBOX_PROVIDER=local`, `AI_PROVIDER=heuristic`, `BILLING_PROVIDER=mock`).

## 2. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```

## 3. Frontend Setup
```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

## 4. Docker Compose
```powershell
docker compose up --build
```
Services defined in `docker-compose.yml`:
- `postgres`: PostgreSQL 16
- `redis`: Redis 7
- `backend`: FastAPI Uvicorn server on port `8000`
- `worker`: Celery worker (`app.workers.celery_app`)
- `frontend`: Vite / Nginx frontend on port `5173`
