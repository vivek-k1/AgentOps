# Deploy AgentOps locally with Docker

This stack is: Postgres (pgvector) + Redis + API + Celery worker + Celery beat + Next.js.

## 1. Install Docker Desktop (Windows)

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
