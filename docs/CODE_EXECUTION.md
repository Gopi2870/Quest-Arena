# QuestArena Coding Execution Engine

## Sandbox Isolation Principle
Untrusted participant code is never executed directly inside the FastAPI web process for graded evaluation. Execution is routed through `app/services/coding_sandbox.py` and background Celery tasks (`app/workers/tasks.py`).

## Supported Provider Adapters
Configured via `SANDBOX_PROVIDER`:
- `local`: Isolated subprocess runner with timeout and memory guards for local development.
- `mock`: Deterministic test adapter for offline CI/testing.
- `piston`: Remote Piston API integration (`PISTON_API_URL`).
- `judge0`: Judge0 CE integration (`JUDGE0_API_URL`, `JUDGE0_API_KEY`).

## Execution Lifecycle
1. Participant submits source code via `POST /api/v1/assessments/coding/submit` (dry-run or graded).
2. Visible test cases run in dry-run mode; hidden test cases (`test_cases.is_hidden = True`) are evaluated only in graded mode and never leaked in API responses.
3. Execution jobs (`execution_jobs`) persist status (`PENDING`, `RUNNING`, `COMPLETED`, `FAILED`), runtime milliseconds, and test pass counts.
4. Verified test pass ratios determine submission score and idempotent XP awards.
