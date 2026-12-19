# AgentOps

Enterprise platform for **designing, executing, monitoring and evaluating** AI-powered business workflows. Deterministic business logic, LLM reasoning, typed tools, retrieval and human approval — with traces you can debug.

The product is **not** a chat app. The flagship path is customer support for a failed payment, ending in a **SANDBOX** refund that never moves real money.

## Architecture

Modular monolith: FastAPI (`services` via `python -m agentops.api`) + Celery workers + Next.js App Router. PostgreSQL (pgvector) is the system of record, including checkpoints. Redis is the broker, pub/sub and rate-limit store.

Executions **never** run inside the HTTP request unless `AGENTOPS_SYNC_WORKER=true` (tests). Published workflow versions are immutable. Sensitive tools interrupt for approval bound to `SHA-256(canonical payload || version id)`. Queue delivery is at-least-once; side effects are guarded by unique idempotency keys.

See `docs/` for the full design: product, architecture, schema, API, design system, security, AI engineering, testing, roadmap.

```
apps/web            Next.js UI
src/agentops        Domain packages (API + worker)
scripts             Seed, eval dataset, MCP demo policies
```

## Local setup

Requires Docker (Postgres 16 + pgvector, Redis) or equivalent. Native Windows steps are in `docs/DEPLOY.md`.

```bash
cp .env.example .env
# optional: uv sync --extra dev
docker compose up --build
```

Landing: http://localhost:3000  
App: http://localhost:3000/login  
API docs: http://localhost:8000/api/v1/docs

**Demo login (synthetic):** `owner@demo.agentops.local` / `demo-password-ok`  
Viewer: `viewer@demo.agentops.local` / `demo-password-ok`

The demo workspace, `[DEMO] Payment support` workflow, SANDBOX customers/transactions, policy documents and a 30+ case evaluation dataset are seeded on API boot.

LLM keys are **optional**. Default provider is `test / deterministic`. GPT, Claude, and OpenRouter keys can be set in `.env` or, after sign-in, in the lower-left **Model keys** panel. The browser submits a key once; the server stores ciphertext and never returns the full secret.

Without Docker, after Postgres/Redis are up:

```bash
uv sync --extra dev
set PYTHONPATH=src
uv run alembic upgrade head
uv run python scripts/seed_demo.py
uv run python -m agentops.api
uv run celery -A agentops.worker.app worker -l info
pnpm install
pnpm dev:web
```

On Windows PowerShell use `$env:PYTHONPATH = "src"`.

## Workflow lifecycle

1. Edit a graph (trigger → classify → retrieve → lookup SANDBOX txn → validate → propose → approval → SANDBOX refund → cited response).
2. Validate and publish an immutable version.
3. Run. Worker checkpoints after each node.
4. Refunds pause in **Approvals**. Approve/reject with a reason. Resume from checkpoint.
5. Inspect the execution timeline (no chain-of-thought).
6. Run the evaluation dataset; assertions are deterministic.

## Security (short)

- Session cookies (httpOnly), CSRF on mutating requests, Argon2id passwords.
- Workspace isolation on every query; RBAC in `src/agentops/workspaces/rbac.py`.
- Retrieved documents are fenced as untrusted; injection heuristic is a mitigation, not a guarantee.
- Secrets redacted at write time. Provider keys stay server-side (env or encrypted store).

## Tests

```bash
uv run pytest tests/unit -q
pnpm --filter @agentops/web test
# Playwright (stack must be running):
pnpm exec playwright test --config playwright.config.ts
```

Do not report tests green unless they were actually executed.

## Benchmarks

See `docs/BENCHMARKS.md`. No invented throughput or accuracy numbers.

## Known limitations

No SSO, no Kubernetes, no real payment processor, no collaborative editing, no webhook triggers, no mobile-first canvas. Execution is at-least-once with idempotent side effects, not exactly-once. Embeddings in the default path are hashed n-grams for local/CI, not a production semantic model.

## License

Proprietary / unlicensed until stated otherwise.
