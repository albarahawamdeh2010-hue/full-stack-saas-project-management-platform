# FlowForge — Full-Stack Project Management Platform

FlowForge is a portfolio project demonstrating a full-stack project and task management application built with FastAPI, React, TypeScript, and PostgreSQL.

## Features

- User registration and login with Argon2 password hashing and JWT access/refresh token handling
- Projects, project memberships, and role-based permissions
- Task creation, assignment, status and priority management
- Comments, activity history, and notifications
- REST API built with FastAPI and SQLAlchemy
- Redis cache integration and Celery background-job scaffold
- Authenticated WebSocket project events
- React + TypeScript frontend
- Docker Compose development environment
- Alembic migration scaffold and GitHub Actions CI

## Tech stack

**Backend:** Python, FastAPI, SQLAlchemy, Alembic, PostgreSQL, Redis, Celery, WebSockets

**Frontend:** React, TypeScript, Vite

**Tooling:** Docker, Docker Compose, pytest, GitHub Actions

## Run locally

1. Copy `.env.example` to `.env` and update the development values.
2. Start Docker Desktop (or another Docker Engine).
3. Run `docker compose up --build` from the repository root.
4. Open the frontend at `http://localhost:5173`; the API is available at `http://localhost:8000`.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for design notes and known limitations.

## Tests

Backend tests can be run with:

```bash
cd backend
python -m pip install -r requirements-dev.txt
pytest -q
```

The current backend test suite passed in the development environment. The frontend production build and full Docker integration have not yet been verified in this environment; GitHub Actions is configured to run backend tests and the frontend build after dependencies are installed.

## Security and production notes

This repository is a learning and portfolio project, not a production-ready hosted service. Use development-only credentials locally. Before production use, add HTTPS, secure cookie and CSRF protections, rate limiting, email verification, password reset, backups, secret rotation, and a deployment-specific security review.
