# AgentOps — System Architecture

Status: Draft for implementation approval
Companion documents: [DATABASE.md](./DATABASE.md), [API.md](./API.md), [AI_ENGINEERING.md](./AI_ENGINEERING.md), [SECURITY.md](./SECURITY.md)

---

## 1. Architectural style

AgentOps is a **modular monolith with independent background workers**:

- One FastAPI application (`services/api`) serves the versioned REST API, SSE streams and OpenAPI docs.
- One Celery worker deployment (`services/worker`) runs workflow executions, document ingestion and evaluation runs. The worker imports the same domain packages as the API — one codebase, two processes.
- One Next.js application (`apps/web`) is the only client.
- PostgreSQL (with pgvector) is the single source of truth: relational data, vector embeddings, full-text search and LangGraph checkpoints.
- Redis is the Celery broker/result backend, the SSE fan-out channel (pub/sub) and the rate-limit counter store.

This is deliberate: no Kubernetes, no microservices, no second database. Module boundaries inside the monolith are strict enough that any module could be extracted later, but extraction is not a goal.

## 2. Repository layout

```
agentops/
  apps/
    web/                     # Next.js App Router, TypeScript strict, Tailwind, shadcn/ui
  services/
    api/                     # FastAPI app: routers, dependencies, SSE
    worker/                  # Celery app: execution, ingestion, evaluation tasks
  packages/
    shared/                  # Shared TS types generated from OpenAPI + Zod schemas
  src/agentops/              # Python domain packages (imported by api and worker)
    auth/                    # Authentication, sessions, CSRF
    workspaces/              # Workspaces, memberships, RBAC policy
    workflows/               # Definitions, graph validation, versioning/publishing
    executions/              # Execution lifecycle, state machine, events
    orchestration/           # LangGraph graph compiler, node runners, checkpointing
    providers/               # LLM provider abstraction (test/Anthropic/OpenAI/Gemini)
    tools/                   # Tool registry, schemas, sandbox services, MCP client
    knowledge/               # Ingestion pipeline, chunking, embedding, hybrid retrieval
    approvals/               # Approval requests, decisions, payload binding
    evaluations/             # Datasets, cases, runs, deterministic + judge scoring
    observability/           # Structured logging, metrics, tracing, usage records
    audit/                   # Append-only audit events
    notifications/           # In-app notifications (approval requested, run failed)
    db/                      # SQLAlchemy models, session management, Alembic env
    core/                    # Settings, errors, pagination, idempotency helpers
  infrastructure/            # Dockerfiles, compose fragments, CI helpers
  tests/                     # pytest (unit/integration), Playwright e2e
  docs/                      # This documentation set
  scripts/                   # Seed, demo-data, benchmark scripts
  docker-compose.yml
  .env.example
  README.md
```

Python packaging uses **uv** with a single `pyproject.toml` and lockfile at the repo root; `services/api` and `services/worker` are thin entrypoints over `src/agentops`. JS packaging uses **pnpm workspaces** (`apps/web`, `packages/shared`).

## 3. System topology

```mermaid
flowchart LR
  subgraph client [Browser]
    web["apps/web — Next.js"]
  end
  subgraph apiproc [API process]
    api["FastAPI /api/v1 + SSE"]
  end
  subgraph workerproc [Worker process]
    worker["Celery + LangGraph"]
  end
  web -->|"REST + SSE (session cookie)"| api
  api -->|"enqueue task"| redis[("Redis — broker, pub/sub, rate limits")]
  redis -->|"deliver task"| worker
  api --> pg[("PostgreSQL + pgvector — domain data, checkpoints, embeddings, FTS")]
  worker --> pg
  worker -->|"publish execution events"| redis
  redis -->|"fan-out to SSE"| api
  worker --> providers["LLM providers: test / Anthropic / OpenAI / Gemini"]
  worker --> mcp["MCP server(s) — allowlisted"]
  worker --> sandbox["Sandbox transaction service (in-process, labeled)"]
  api -. traces/metrics .-> obs["Langfuse / OTel collector (optional)"]
  worker -. traces/metrics .-> obs
```

## 4. Module boundaries and dependency rules

Modules communicate through explicit Python interfaces, not by reaching into each other's tables or internals.

| Module | Owns | May depend on | Must not depend on |
|---|---|---|---|
| `auth` | users, sessions, password hashing, CSRF | `db`, `core` | everything else |
| `workspaces` | workspaces, memberships, RBAC checks | `auth`, `db` | `orchestration`, `providers` |
| `workflows` | definitions, validation, versions | `workspaces` | `orchestration` internals |
| `executions` | execution records, state machine, events, SSE payloads | `workflows`, `workspaces` | provider SDKs |
| `orchestration` | LangGraph compilation, node runners, checkpoint store | `executions`, `tools`, `providers`, `knowledge`, `approvals` | HTTP layer |
| `providers` | LLM client abstraction, usage metering | `core` | domain modules |
| `tools` | registry, validation, sandbox services, MCP client | `core`, `db` | `orchestration` |
| `knowledge` | ingestion, chunks, retrieval | `workspaces`, `providers` (embeddings) | `executions` |
| `approvals` | approval requests/decisions, payload hashing | `executions`, `workspaces` | `providers` |
| `evaluations` | datasets, runs, scoring | `executions`, `workflows` | — |
| `observability`, `audit`, `notifications` | cross-cutting sinks | `core`, `db` | domain logic |

Enforcement: import-linter contract in CI fails the build on a violating import. This is the concrete defense against the "giant service file / circular dependency" failure mode.

Key interfaces (defined as Python `Protocol`s in each module's `ports.py`):

- `LLMProvider.complete(request: CompletionRequest) -> CompletionResult` — the only way any code talks to a model. Implementations: `TestProvider`, `AnthropicProvider`, `OpenAIProvider`, `GeminiProvider`, `OpenAICompatibleProvider`.
- `Tool.invoke(args: ValidatedArgs, ctx: ToolContext) -> ToolResult` — the only way the engine executes a tool; `ctx` carries workspace, execution, idempotency key and the caller's authorization.
- `Retriever.search(query, kb_id, k) -> list[ScoredChunk]` — retrieval behind an interface so hybrid/rerank strategies are swappable and testable.
- `CheckpointStore` — wraps the LangGraph Postgres checkpointer so the engine does not leak LangGraph types into `executions`.
- `EventSink.emit(ExecutionEvent)` — writes the event row and publishes to Redis in one place.

## 5. Execution lifecycle

### 5.1 Request vs. asynchronous work

HTTP requests never run workflows. `POST /api/v1/executions` validates input against the trigger schema, creates the `executions` row in state `queued` inside a transaction, enqueues a Celery task with the execution ID, and returns `202` immediately. All model calls, tool calls and retrievals happen in the worker.

### 5.2 Execution state machine

```mermaid
stateDiagram-v2
  [*] --> queued
  queued --> running : worker claims (atomic UPDATE)
  queued --> cancelled : user cancels
  running --> awaiting_approval : approval node interrupt
  running --> completed
  running --> failed : error / budget exceeded
  running --> cancelled : cooperative cancel
  running --> timed_out : execution deadline
  awaiting_approval --> running : decision recorded, task re-enqueued
  awaiting_approval --> timed_out : approval TTL expired
  awaiting_approval --> cancelled : user cancels
  completed --> [*]
  failed --> [*]
  cancelled --> [*]
  timed_out --> [*]
```

All transitions are guarded `UPDATE ... WHERE status = :expected` statements inside transactions; an unexpected current state aborts the transition. This is what makes duplicate Celery delivery safe: the second delivery fails to claim `queued -> running` and exits as a no-op.

### 5.3 Execute → approve → resume sequence

```mermaid
sequenceDiagram
  participant U as Operator (browser)
  participant A as API
  participant R as Redis
  participant W as Worker
  participant P as Postgres

  U->>A: POST /executions (input)
  A->>P: INSERT execution (queued) [tx]
  A->>R: enqueue run_execution(id)
  A-->>U: 202 {execution_id}
  U->>A: GET /executions/{id}/events (SSE)
  R->>W: deliver task
  W->>P: claim queued->running [tx]
  loop per node
    W->>P: step start, checkpoint, events
    W->>R: publish event
    R-->>A: fan-out
    A-->>U: SSE event
  end
  W->>P: approval node: INSERT approval_request,\nstatus running->awaiting_approval, checkpoint [tx]
  Note over W: worker releases the task — nothing blocks
  U->>A: POST /approvals/{id}/decision (approve, reason)
  A->>P: record decision, verify payload hash,\nstatus awaiting_approval->running [tx]
  A->>R: enqueue resume_execution(id)
  R->>W: deliver task
  W->>P: load checkpoint, resume graph
  W->>P: execute approved tool (idempotency key)
  W->>P: status running->completed [tx]
  W->>R: publish terminal event
  A-->>U: SSE completed
```

Design notes:

- **Interrupt, don't block.** An approval node persists the checkpoint and ends the Celery task. No worker slot is held while a human decides (decisions can take hours).
- **Resumption is a fresh task.** The decision handler re-enqueues; any worker can pick it up and rehydrate from the Postgres checkpoint.
- **Approval binding.** The approval request stores a SHA-256 hash of the canonicalized tool payload plus the workflow version ID. On resume, the engine re-derives the hash from the checkpointed payload and refuses to execute on mismatch (see SECURITY.md §7).
- **Crash recovery.** If a worker dies mid-run, Celery redelivery (ack-late) re-runs the task; the engine resumes from the last checkpoint. Side-effecting tools check their idempotency key in `tool_invocations` before acting, so a replayed step cannot double-execute.
- **Cancellation** sets a `cancel_requested_at` flag; the engine checks it at every node boundary and exits cleanly as `cancelled`. Queued executions are cancelled by a guarded state transition that beats the worker's claim.

### 5.4 Live updates (SSE)

Events are written to `execution_events` (source of truth) and published to a Redis channel `exec:{id}`. The API's SSE endpoint replays events after the client's `Last-Event-ID` from Postgres, then streams live from Redis — reconnects are lossless. Payloads are sanitized before storage (see SECURITY.md §9); the stream never carries secrets or raw provider responses.

## 6. Background processing model

| Queue | Tasks | Concurrency notes |
|---|---|---|
| `executions` | `run_execution`, `resume_execution` | `acks_late=True`, per-workspace concurrency cap (Redis token bucket) |
| `ingestion` | `ingest_document` (parse → chunk → embed) | CPU/IO heavy; isolated so a big PDF can't starve executions |
| `evaluations` | `run_evaluation` (fans out per-case executions) | Lowest priority |
| `housekeeping` | approval-TTL sweep, execution-deadline sweep, stale-`running` reaper | Celery beat, every minute |

Retry policy: exponential backoff with jitter, bounded attempts (defaults: tools 3, model calls 2, ingestion 3), after which the unit fails with a structured error. Dead tasks land in a failed state visible in the UI — there is no silent dead-letter hole.

## 7. Frontend architecture

- **Next.js App Router**, route groups: `(auth)` for login/register, `(app)` for the authenticated shell with the nine navigation sections (Overview, Workflows, Executions, Approvals, Knowledge, Tools, Evaluations, Observability, Settings).
- **TanStack Query** for all server state (queries keyed by workspace); **Zustand** only for genuinely client-local state (editor selection, undo/redo stack, command palette, panel sizes).
- **Workflow editor**: React Flow canvas; graph document mirrors the server-side definition schema; client-side validation mirrors server validation for instant feedback, but the server remains authoritative.
- **SSE client** feeds execution pages and patches TanStack Query caches so list views and detail views stay consistent.
- `packages/shared` holds the OpenAPI-generated API client/types plus Zod schemas for workflow graph documents, keeping frontend and backend contracts in lockstep.
- Auth is session-cookie based; the Next.js app calls the API directly (same-site in dev via compose network / rewrites), no token storage in JS.

## 8. Configuration and environments

- All configuration via environment variables parsed by a single Pydantic `Settings` object; `.env.example` documents every variable with placeholders.
- `APP_ENV=development|test|production` gates behavior (e.g. the deterministic test provider is registered always, but production refuses to run workflows configured with it unless explicitly allowed).
- Optional capabilities requiring external credentials (real LLM providers, Langfuse) degrade explicitly: the UI shows "provider not configured", never a fake success.

## 9. Key trade-offs

| Decision | Alternative | Why this way |
|---|---|---|
| Modular monolith | Microservices | One deploy surface, transactional integrity across modules, honest for the team size; boundaries enforced by import-linter instead of network calls. |
| Postgres for checkpoints, vectors and FTS | Dedicated vector DB + Redis checkpoints | One backup/recovery story; transactions spanning execution state and checkpoints; pgvector + `tsvector` are adequate at this scale. |
| SSE over WebSockets | WebSockets | Server→client only is all we need; SSE is simpler, proxy-friendly, auto-reconnecting with `Last-Event-ID` replay. |
| Interrupt-and-requeue approvals | Long-polling worker holds the graph | Worker slots are never held hostage by human latency; survives restarts by construction. |
| Session cookies | JWT in localStorage | httpOnly cookies remove token theft via XSS; CSRF handled with a double-submit token. |
| Shared Python domain package for API + worker | Separate codebases | Single schema/model definition; eliminates drift between enqueue-side and execute-side logic. |

Known limitations are consolidated in [ROADMAP.md](./ROADMAP.md) §Limitations.
