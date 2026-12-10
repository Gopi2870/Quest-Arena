# Contributing to QuestArena

## Branch & Commit Workflow
- Create feature branches from `develop` (e.g., `feature/deep-backend-v31`).
- Use conventional commits (`feat(...)`, `fix(...)`, `perf(...)`, `docs(...)`, `test(...)`).
- Never commit `.env`, `*.db`, `*.sqlite`, or credentials.
- Never force-push `main` or `develop`.

## Required Quality Gates
Before merging to `develop`:
1. `backend/.venv/Scripts/ruff.exe check backend/app backend/tests`
2. `backend/.venv/Scripts/alembic.exe upgrade head`
3. `backend/.venv/Scripts/python.exe -m pytest -v`
4. `npm --prefix frontend test`
5. `npm --prefix frontend run build`
