# FlowForge — Full-Stack SaaS Project Management Platform

FlowForge is a portfolio-grade, modular project-management SaaS starter built with FastAPI, React + TypeScript, PostgreSQL, Redis, Celery, WebSockets, Docker, and GitHub Actions.

## Current implementation scope

- Email/password registration and login with Argon2 password hashing.
- Short-lived JWT access tokens and rotating, revocable refresh tokens.
- Role-based project permissions (`owner`, `admin`, `member`, `viewer`).
- Projects, tasks, task comments, activity events, and in-app notifications.
- Paginated project/task endpoints and task filtering.
- WebSocket project event channel (authenticated access token).
- Redis-backed cache helper and Celery background notification task.
- Alembic migration scaffold, Docker Compose, and CI workflow.
- React/TypeScript client with login/register and project/task workflows.

## Run locally

Requirements: Docker Desktop.

1. Copy `.env.example` to `.env` and replace the development secrets.
2. Start services: `docker compose up --build`.
3. Apply migrations in another terminal: `docker compose exec api alembic upgrade head`.
4. Open the frontend at http://localhost:5173 and API docs at http://localhost:8000/docs.

The Compose stack uses PostgreSQL, Redis, FastAPI, Celery worker, and Vite.

## Run backend tests

```bash
cd backend
python -m venv .venv
# Activate the environment, then:
pip install -r requirements-dev.txt
pytest -q
```

Tests use an isolated SQLite database and do not require PostgreSQL or Redis.

## Security notes

This is a learning/portfolio project, not a production-certified service. Before production deployment, add HTTPS termination, secure cookie-based refresh-token transport, CSRF protection if cookies are used, rate limiting, email verification, password reset, secret rotation, audit retention policies, dependency scanning, backups, and a formal threat model. Set strong unique secrets in `.env`; never commit `.env`.

## Architecture

- `backend/app`: API, models, schemas, auth, permissions, services, cache, jobs, WebSockets.
- `backend/alembic`: migration configuration and initial migration.
- `frontend`: React + TypeScript single-page app.
- `.github/workflows`: CI checks.

See `docs/ARCHITECTURE.md` for design notes.
