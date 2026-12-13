# Architecture

## Request flow
React SPA -> FastAPI routers -> authorization dependencies -> SQLAlchemy session -> PostgreSQL. Redis is used for cache and Celery broker/result backend. WebSocket clients authenticate with an access JWT and subscribe to a project channel.

## Data model
- User 1..N Membership N..1 Project
- Project 1..N Task
- Task 1..N Comment
- Project 1..N Activity
- User 1..N Notification
- User 1..N RefreshToken

## Authorization
A project membership is required to read project resources. `viewer` can read; `member` can create/update tasks and comments; `admin` can manage membership and delete projects; `owner` is the project creator. Passwords are Argon2-hashed. Access tokens are short-lived; refresh tokens are stored by JTI and rotated on use.

## Reliability boundaries
Redis cache failures are intentionally non-fatal. Celery notification delivery is a stub task showing the queue boundary; it is not connected to email or push delivery. The in-memory WebSocket manager works for a single API process; multi-instance deployments need a Redis pub/sub fan-out layer.

## Production hardening still required
Refresh tokens are returned in JSON for this educational demo. A production browser app should prefer secure, HttpOnly, SameSite cookies with CSRF protection. Add rate limits, email verification, password recovery, audit retention, database backups, observability, and deployment secrets management before production use.
