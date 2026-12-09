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
