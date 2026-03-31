# Agentic AI Orchestration Platform

A production-ready web application for visually designing, executing, and monitoring multi-agent AI workflows. The platform orchestrates specialized AI agents that collaborate to complete high-level user goals, with LangGraph for orchestration, human-in-the-loop checkpoints, and real-time streaming.

## Tech Stack

- **Frontend:** Next.js 14 (App Router), TypeScript (strict), Tailwind CSS, shadcn/ui, React Flow v11, Zustand, TanStack Query v5, native WebSocket
- **Backend:** Python 3.11, FastAPI (async), LangGraph 0.2+, LangChain 0.3+, Redis 7, PostgreSQL 16, SQLAlchemy 2.0 (async), Alembic, Celery, Pydantic v2
- **LLM:** Provider-agnostic (OpenAI, Anthropic, Groq)
- **Memory:** Chroma (self-hosted)
- **Deployment:** Docker Compose, Nginx (reverse proxy, SSL, WebSocket)

## Prerequisites

- Docker and Docker Compose
- Node 20 (for local frontend dev)
- Python 3.11 (for local backend/worker dev)

## Quick Start (Docker)

1. Clone and enter the project:
   ```bash
   cd "Agentic AI Orchestration Platform"
   ```

2. Copy environment file:
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and set at least `SECRET_KEY` and optional LLM keys (`OPENAI_API_KEY`, etc.).

3. Run migrations (from host, against Postgres in Docker):
   ```bash
   cd backend && pip install -r requirements.txt && alembic -c alembic.ini upgrade head && cd ..
   ```
   Or run migrations inside the backend container after bringing the stack up.

4. Start all services:
   ```bash
   docker-compose up -d
   ```

5. Open the app:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - Health: http://localhost:8000/health

6. Create a user via the Register page, then log in and create a project and workflow.

## Local Development (without Docker)

1. Start PostgreSQL 16, Redis 7, and Chroma (e.g. via Docker or local install).
2. Set `.env` with `DATABASE_URL`, `REDIS_URL`, `CHROMA_URL` pointing to local services.
3. Backend:
   ```bash
   cd backend && pip install -r requirements.txt && alembic -c alembic.ini upgrade head && uvicorn api.main:app --reload --port 8000
   ```
4. Worker (separate terminal):
   ```bash
   cd backend && celery -A worker.tasks worker -l info
   ```
   (Ensure `worker` is on PYTHONPATH; from repo root you may run `PYTHONPATH=backend python -m celery -A worker.tasks worker -l info`.)
5. Frontend:
   ```bash
   cd frontend && npm install && npm run dev
   ```
6. Use http://localhost:3000 and set `NEXT_PUBLIC_API_URL=http://localhost:8000`, `NEXT_PUBLIC_WS_URL=ws://localhost:8000` in `.env`.

## Production (VPS)

1. Use `docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d`.
2. Set `.env.prod` with production URLs, strong `SECRET_KEY`, and LLM keys.
3. Place SSL certificates (e.g. Let's Encrypt) in a volume mounted at `/etc/nginx/certs/` and uncomment the SSL block in `nginx/nginx.conf`.
4. Ensure Nginx proxies `/api/` and `/ws/` to the backend with WebSocket upgrade headers (included in the provided config).

## Health Checks

- Backend: `GET http://localhost:8000/health`
- Frontend: `GET http://localhost:3000/`
- Nginx: `nginx -t`

## Triggering a Workflow

- From the UI: open a workflow and use "Run" (or trigger from the project/workflow page when the button is added).
- Via API: `POST /api/workflows/{workflow_id}/trigger` with optional body `{"input_payload": {...}}`. Use cookies (logged-in user) or `X-API-Key` header (programmatic key from Settings → API Keys).

## Project Structure

- `frontend/` — Next.js 14 app, React Flow canvas, run dashboard, auth, project/workflow/runs pages
- `backend/` — FastAPI, auth, projects, workflows, runs, memory, WebSocket, orchestrator (LangGraph/engine, handoff, checkpoint), LLM providers, tools
- `worker/` — Celery tasks for workflow execution
- `nginx/` — Nginx config for reverse proxy and WebSocket

All secrets and config come from environment variables (see `.env.example`). No hardcoded credentials.
