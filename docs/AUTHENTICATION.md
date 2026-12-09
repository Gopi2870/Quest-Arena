# QuestArena Authentication & RBAC Guide

## Overview
QuestArena uses stateless JWT access tokens paired with database-backed refresh sessions (`user_sessions`) and scoped developer API keys (`user_api_keys`).

## Roles
- `PARTICIPANT`: Standard competitor accessing challenges, arena rooms, teams, tournaments, mentorship, and rewards.
- `ORGANIZER`: Creates and manages challenges, question banks, and tournaments.
- `ORGANIZATION_ADMIN`: Manages organization cohorts, announcements, private competitions, and member analytics.
- `EVALUATOR`: Reviews design submissions and applies rubric scores and feedback.
- `SUPER_ADMIN`: Full platform administration, moderation, feature flags, and audit log inspection.

## Endpoints
- `POST /api/v1/auth/register`: Register a new user account (bcrypt password hashing).
- `POST /api/v1/auth/login`: Authenticate and receive access + refresh JWTs; creates a `UserSession` record.
- `POST /api/v1/auth/refresh`: Rotate/refresh access token using a valid, non-revoked refresh token.
- `GET /api/v1/auth/me`: Return authenticated user profile.
- `GET /api/v1/users/sessions`: List active sessions for the current user.
- `POST /api/v1/users/sessions/{session_id}/revoke`: Revoke a specific session.
- `POST /api/v1/users/api-keys`: Create a scoped developer API key (hashed with SHA-256).
- `POST /api/v1/users/change-password`: Verify current password and update password hash.
- `POST /api/v1/auth/verify-email/request` & `POST /api/v1/auth/verify-email/confirm`: Issue and verify SHA-256 hashed email verification tokens.
- `POST /api/v1/auth/password-reset/request` & `POST /api/v1/auth/password-reset/confirm`: Issue reset tokens and update passwords while revoking active `UserSession` records.
- `GET /api/v1/auth/mfa/status`, `POST /api/v1/auth/mfa/setup`, `POST /api/v1/auth/mfa/enable`, `POST /api/v1/auth/mfa/disable`: RFC 6238 TOTP MFA setup, verification, backup codes, and disablement.
- `GET /api/v1/auth/login-history`: View recent login attempts (`success` / `failed`, IP, user agent).
