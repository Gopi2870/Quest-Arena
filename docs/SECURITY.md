# QuestArena Security Architecture

## Authentication & Token Lifecycle
- **Password Hashing**: `passlib` / `bcrypt` password hashing via `app/core/security.py`.
- **JWT Tokens**: Signed HS256 access tokens (`ACCESS_TOKEN_EXPIRE_MINUTES`) and refresh tokens (`REFRESH_TOKEN_EXPIRE_DAYS`) with `jti` identifiers.
- **Session Tracking & Revocation**: Active user sessions stored in `user_sessions` (`app/models/auth_ext.py`), and revoked JWT SHA-256 digests enforced in `revoked_tokens` (`app/core/security.py`, `POST /api/v1/auth/logout`).
- **Auth Cache Protection**: Responses under `/api/v1/auth` include `Cache-Control: no-store`.

## HTTP Security Headers & Tracing
Every HTTP response passes through `add_security_and_tracing_headers` in `app/main.py`:
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Permissions-Policy: geolocation=(), microphone=(), camera=()`
- `X-XSS-Protection: 1; mode=block`
- `X-Request-ID` & `X-Process-Time-Ms` for request correlation

## Authorization & Multi-Tenant Isolation
- Role-based dependencies enforce `PARTICIPANT`, `ORGANIZER`, `ORGANIZATION_ADMIN`, `EVALUATOR`, and `SUPER_ADMIN` boundaries.
- Organization-scoped cohorts, announcements, and private challenges verify membership before returning or mutating records.

## Coding Sandbox & Payment Safety
- Untrusted code execution is delegated to `app/services/coding_sandbox.py` (`local`, `mock`, `piston`, `judge0` adapters).
- Billing webhooks (`app/api/v1/webhooks.py`) verify HMAC signatures and enforce idempotency keys without storing raw card data.
