# Deploy AgentOps

Public demo (Railway, not this PC): https://agentops-production-c5ecb181.up.railway.app

The hosted demo sleeps after idle time on the free plan. The first request can take a short while to wake. Demo login: `owner@demo.agentops.local` / `demo-password-ok`.

## Local


This stack is: Postgres (pgvector) + Redis + API + Celery worker + Celery beat + Next.js.

Preferred path is Docker Compose. If Docker Desktop is not available, use the native Windows path at the bottom of this file.

## Docker Desktop (Windows)

1. Install [Docker Desktop](https://www.docker.com/products/docker-desktop/).
2. Enable the WSL 2 backend (Ubuntu is already the default distro on this machine).
3. Start Docker Desktop and wait until it says **Engine running**.
4. Confirm:

```powershell
docker version
docker compose version
```

## 2. Environment

From the repo root:

```powershell
cd F:\AgentOps
copy .env.example .env
```

Keep `APP_BASE_URL=http://localhost:3000`. Leave LLM keys empty to use the deterministic test provider.

## 3. Run

```powershell
docker compose up --build
```

First build takes several minutes (Python images + Next.js standalone build).

- UI: http://localhost:3000
- API docs: http://localhost:8000/api/v1/docs
- Demo: `owner@demo.agentops.local` / `demo-password-ok`

The API container runs migrations and seeds the demo workspace on startup.

## 4. Stop

```powershell
docker compose down
```

Data stays in the `pgdata` volume. To wipe it: `docker compose down -v`.

## Native Windows (no Docker)

Use this when Docker Desktop cannot be installed.

1. PostgreSQL 16 with the `vector` extension, database `agentops`, role `agentops`.
2. Redis reachable at `localhost:6379` (Windows Redis or `wsl redis-server`).
3. Copy `.env.example` to `.env` and set:
   - `DATABASE_URL=postgresql+psycopg://agentops:YOUR_PASSWORD@localhost:5432/agentops`
   - `REDIS_URL=redis://localhost:6379/0`
   - `AGENTOPS_SYNC_WORKER=true` so runs complete without a Celery worker
4. From the repo root:

```powershell
$env:PYTHONPATH = "F:\AgentOps\src"
$env:AGENTOPS_SYNC_WORKER = "true"
uv sync --extra dev
uv run alembic upgrade head
uv run python scripts/seed_demo.py
uv run uvicorn agentops.api.main:app --host 0.0.0.0 --port 8000
```

In a second terminal:

```powershell
pnpm install
pnpm --filter @agentops/web dev
```

- Landing: http://localhost:3000
- UI: http://localhost:3000/login
- Demo: `owner@demo.agentops.local` / `demo-password-ok`

Run `[DEMO] Payment support` with customer `cust_demo_002`, payment attempt `pay_demo_failed_002`, and a failed-payment message. The run pauses in Approvals. Approving executes a SANDBOX refund only. The editor Run button uses that same demo payload.
