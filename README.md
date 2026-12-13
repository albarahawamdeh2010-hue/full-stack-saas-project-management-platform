# FlowForge — Full-Stack Project Management Platform

![CI](https://github.com/albarahawamdeh2010-hue/full-stack-saas-project-management-platform/actions/workflows/ci.yml/badge.svg)

FlowForge is a full-stack project-management application built as a software engineering portfolio project. It combines a React + TypeScript frontend with a FastAPI backend and a PostgreSQL/Redis service layer.

> **Project status:** Source code and automated CI are public. A public hosted demo is not yet configured. GitHub Actions builds the frontend, runs backend tests, and performs a Docker Compose smoke test on pushes and pull requests.

## Features
- Account registration and sign-in with Argon2 password hashing.
- JWT access tokens and rotating, revocable refresh tokens.
- Project membership and role-based access (owner, admin, member, viewer).
- Project and task creation, listing, updates, and status tracking.
- Task comments, activity events, and in-app notifications.
- FastAPI REST endpoints and authenticated WebSocket project events.
- PostgreSQL persistence, Redis integration, and a Celery worker.
- Alembic migration scaffold and Docker Compose development stack.
- GitHub Actions checks for backend, frontend, and Docker startup.

## Technology
| Layer | Tools |
|---|---|
| Frontend | React, TypeScript, Vite, Lucide |
| Backend | Python, FastAPI, SQLAlchemy, Pydantic |
| Authentication | Argon2, JWT |
| Data | PostgreSQL, SQLite for tests |
| Background services | Redis, Celery |
| Realtime | WebSockets |
| DevOps | Docker, Docker Compose, GitHub Actions, Alembic |

## Run with Docker
Requirements: Docker Desktop with Docker Compose.

1. Clone this repository.
2. Copy `.env.example` to `.env`.
3. Replace `SECRET_KEY` with a long random value for any non-local use.
4. Start services: `docker compose up --build -d`.
5. Apply migrations: `docker compose exec api alembic upgrade head`.
6. Open the frontend at http://localhost:5173, API health at http://localhost:8000/health, and API docs at http://localhost:8000/docs.

Stop with `docker compose down`. Add `-v` only if you also want to delete the local PostgreSQL data volume.

## Run tests locally
Backend:
```bash
cd backend
python -m venv .venv
# Activate the virtual environment
pip install -r requirements-dev.txt
PYTHONPATH=. pytest -q
```

Frontend:
```bash
cd frontend
npm install
npm run build
```

## Continuous integration
Every push to `main` and pull request targeting `main` triggers backend pytest, the frontend TypeScript/Vite production build, and a Docker Compose smoke test that validates configuration, builds and starts services, applies migrations, and checks API health.

See the [Actions history](https://github.com/albarahawamdeh2010-hue/full-stack-saas-project-management-platform/actions).

## Repository layout
```text
backend/       FastAPI app, SQLAlchemy models, migrations, tests
frontend/      React + TypeScript application
docs/          Architecture notes
.github/       CI workflow
docker-compose.yml
.env.example
```

## Deployment and security notes
This is a learning/portfolio application, not a production-certified SaaS. Do not use it for sensitive or important business data. Before public production use, it needs a security review and additional hardening, including secure cookie-based refresh-token handling, CSRF protection where applicable, rate limiting, email verification, password reset, secret rotation, backups, dependency scanning, and monitoring. WebSocket connection management is currently in-memory and is not designed for multi-instance horizontal scaling.

Never commit a real `.env` file, API key, password, or production secret. The checked-in `.env.example` contains development-only placeholders.

## License
No license has been added yet. Until a license is added, the repository is publicly viewable but reuse and redistribution are not automatically granted.