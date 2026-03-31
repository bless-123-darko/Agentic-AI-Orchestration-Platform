# How to Access the Site

## Option 1: Run with Docker (recommended)

### 1. Start all services

From the project root (where `docker-compose.yml` and `.env` are):

```bash
docker compose up -d
```

Or with older Docker:

```bash
docker-compose up -d
```

This starts: PostgreSQL, Redis, Chroma, backend (port **8002**), worker, frontend (port **3000**), and Nginx (port 80).

### 2. Run database migrations

After the first start, create the tables:

```bash
docker compose exec backend sh -c "cd /app && alembic -c alembic.ini upgrade head"
```

(With older Docker: `docker-compose exec backend ...`)

### 3. Open the site

- **Frontend (main app):** http://localhost:3000  
- **Backend API / health:** http://localhost:8002/health  

Register a user at http://localhost:3000/register, then log in and use the app.

---

## Option 2: Run without Docker (local dev)

You need **PostgreSQL**, **Redis**, and **Chroma** running (and a database created with user **Blessed** and your password).

### 1. Create the database (if not already)

In PostgreSQL, create the database (with or without spaces in the name). If you use spaces:

```sql
CREATE USER "Blessed" WITH PASSWORD '123456789';
CREATE DATABASE "Agentic AI Orchestration Platform" OWNER "Blessed";
```

### 2. Run migrations

From the project root:

```bash
cd backend
pip install -r requirements.txt
alembic -c alembic.ini upgrade head
```

### 3. Start Redis and Chroma

- Redis: `redis-server` (or start Redis as a service) on port 6379.
- Chroma: run Chroma (e.g. in Docker) so it’s reachable at `http://localhost:8001`.

### 4. Start the backend (port 8002)

```bash
cd backend
uvicorn api.main:app --host 0.0.0.0 --port 8002
```

### 5. Start the worker (separate terminal)

From project root (so the `worker` package is found):

```bash
cd backend
set PYTHONPATH=%CD%   rem Windows
celery -A worker.tasks worker -l info
```

### 6. Start the frontend

```bash
cd frontend
npm install
npm run dev
```

### 7. Open the site

- **Frontend:** http://localhost:3000  
- **Backend:** http://localhost:8002  

Register at http://localhost:3000/register, then log in.

---

## If something fails

- **Port 8002 in use:** Change `8002` in `.env` (and in `docker-compose.yml` for the backend port mapping) to another port (e.g. 8003).
- **Database connection error:** Check that PostgreSQL is running, and that `DATABASE_URL` in `.env` matches your DB name and user (use `Agentic%20AI%20Orchestration%20Platform` if the DB name has spaces).
- **Frontend can’t reach API:** Ensure `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_WS_URL` in `.env` use the same host and port as the backend (e.g. `http://localhost:8002` and `ws://localhost:8002`).
