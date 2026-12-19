# AgentOps — Implementation Roadmap

Status: Draft for implementation approval
Rule: complete and verify each phase (lint, types, tests actually run) before starting the next. Update this file with real progress; do not pre-check phases.

Tooling locked: **pnpm** workspaces (JS), **uv** (Python). LLM keys are optional; the deterministic `TestProvider` is required for local/CI.

---

## Phase 1 — Foundation

**Goal:** A runnable skeleton: identity, workspaces, app shell, design tokens, CI, compose.

**Deliverables**
- Git repo; monorepo layout from ARCHITECTURE.md (`apps/web`, `services/api`, `services/worker`, `src/agentops`, `packages/shared`, `infrastructure`, `tests`, `scripts`)
- `pyproject.toml` + uv lock; `pnpm-workspace.yaml` + lockfile
- Docker Compose: Postgres 16 + pgvector, Redis, api, worker, web
- Alembic migrations for users, sessions, workspaces, memberships, audit_events, notifications
- Auth (register/login/logout/csrf/me) + workspace CRUD + memberships + RBAC dependency
- Next.js App Router shell: nav, workspace switcher, breadcrumbs, command palette stub, theme toggle, tokens from DESIGN_SYSTEM.md, SVG mark
- `.env.example`, healthz/readyz
- GitHub Actions: ruff, tsc, unit tests for auth/workspaces
- Seed: demo workspace + owner user

**Definition of done**
- `docker compose up` yields a login screen that uses the design tokens (no purple gradients).
- User can register, create a workspace, invite a second user (seed), switch roles; API denies viewer from PATCH workspace.
- Ruff + pytest auth/isolation tests + `tsc --noEmit` actually run and pass.
- No application feature is a placeholder button.

## Phase 2 — Workflow platform

**Goal:** Visual editor, graph validation, persistence, publishing, versioning.

**Deliverables**
- Tables: workflows, workflow_versions, agent_configurations
- Graph JSON schema shared (Pydantic + Zod)
- Validator (cycles, disconnects, missing config, schema compatibility, node cap)
- Editor: three-pane layout, eight node types, connect/delete, inspector, undo/redo, minimap, zoom/pan, shortcuts, optimistic `lock_version`
- Publish creates immutable version; executions not yet runnable (Run can validate-only or 501 hidden — **do not show a fake Run success**)
- OpenAPI client generation into `packages/shared`

**Definition of done**
- User can build the flagship graph, see validation errors, save draft, publish v1, reload and see the same graph.
- Concurrent save with stale `lock_version` returns 409.
- Published `graph` cannot be mutated via API.
- Frontend + backend validation tests pass.

## Phase 3 — Agent execution

**Goal:** LangGraph runtime, providers, tool registry, workers, execution state.

**Deliverables**
- Tables: executions, execution_steps, execution_events, tool_configurations, tool_invocations, model_usage_records
- Celery worker, queues, claim/resume, idempotency
- Provider abstraction + TestProvider fixtures for the flagship path
- Tool registry with the seven initial tools backed by **in-process sandbox** customer/transaction/ticket data (labeled SANDBOX)
- Compile published graphs; run flagship workflow end-to-end **without** RAG/approval yet: classify → lookup → validate → propose → (skip sensitive) draft response **or** stop at a stub approval node that marks `awaiting_approval` if the tool is sensitive
- Execution list + basic detail (status, steps)
- Cancel + budgets (steps/timeout)

**Definition of done**
- `POST /executions` returns 202; worker completes a non-refund TestProvider path to `completed`.
- Duplicate task delivery does not double-create steps.
- TestProvider path runs with no API keys.
- Unit tests for state machine, tool schema validation, duplicate delivery pass.
- UI shows real statuses, not mocked charts.

**Note:** Full approval resume and RAG may still be incomplete at the end of Phase 3; the sensitive path must **pause** (`awaiting_approval`) rather than silently refund. Completing the pause is required; completing resume is Phase 4.

## Phase 4 — Knowledge and approvals

**Goal:** Ingestion, hybrid retrieval, citations, human approval, resumption.

**Deliverables**
- Tables: knowledge_bases, documents, document_chunks (pgvector + tsvector)
- Async ingestion, status, failure reasons
- Hybrid search + rerank; untrusted fencing; citation subset check
- Approval inbox UI + API; payload hash binding; resume task
- Sandbox refund executes **once** after approve; reject path drafts rejection response
- MCP client + one allowlisted integration (stdio mock server acceptable if labeled)
- Seed policy PDFs/text and sandbox transactions

**Definition of done**
- Flagship 12-step path works with TestProvider: retrieve cites policy, approval required for refund, approve resumes, sandbox refund row = 1, response includes citation ids.
- Tampered payload after approval fails closed.
- Duplicate resume does not double-refund.
- Prompt-injection fixture flagged / does not unauthorized-refund.
- Knowledge upload of an invalid type is rejected; a corrupt PDF shows a failure reason.

## Phase 5 — Observability

**Goal:** Live events, debugging UI, metrics, audit.

**Deliverables**
- SSE with `Last-Event-ID` replay
- Execution detail: timeline, graph overlay, JSON inspector, errors, retries, tokens, cost estimates
- Overview dashboard from real SQL aggregations; honest empty states
- Structured logging with `request_id` / `execution_id`
- Audit log UI (admin)
- Optional Langfuse/OTel exporter behind env flags (no fake "connected" state)

**Definition of done**
- Running an execution with the UI open streams node events without refresh; reconnect replays missed events.
- Dashboard numbers match table counts on the seeded demo.
- Redaction tests: a fake key in a tool result is stored as `[redacted]`.
- Health/ready endpoints used by compose healthchecks.

## Phase 6 — AI evaluations

**Goal:** Datasets, deterministic scoring, comparison, regression.

**Deliverables**
- Tables: evaluation_datasets, evaluation_cases, evaluation_runs, evaluation_results
- ≥ 30-case `support_eval_v1.json` imported by seed
- Run runner (async, uses same execution engine + TestProvider)
- Deterministic assertions + optional judge (disabled in CI)
- Compare two runs in UI
- CI regression against pinned baseline

**Definition of done**
- User starts a run from the UI, watches it complete, inspects a failing case's execution trace.
- Playwright step 10 (TESTING.md) passes.
- Baseline regression test actually runs in CI.
- Judge, if enabled locally, cannot change a deterministic fail into a pass.

## Phase 7 — Production hardening

**Goal:** Security review, recovery, performance, a11y, responsive, deployment docs.

**Deliverables**
- Walk SECURITY.md checklist; fix gaps
- Housekeeping: approval TTL, execution deadline, stale-running reaper, checkpoint retention
- `scripts/benchmark_support.py` → `docs/BENCHMARKS.md` with **measured** numbers
- UI QA at 1440/1024/768/390; reduced-motion; contrast
- Backup/restore notes; production compose/env guidance
- Rate-limit tests; upload cap tests
- Accessibility pass on shell, tables, dialogs, editor (keyboard)

**Definition of done**
- Documented recovery: kill worker mid-run, compose restart, execution resumes or fails cleanly; no duplicate sandbox refund.
- Benchmarks file contains conditions + measured latencies or an explicit "not measured" — no inventions.
- Playwright E2E still green.
- No secrets in git (`git grep` on `.env` patterns).

## Phase 8 — Portfolio readiness

**Goal:** The repository explains itself.

**Deliverables**
- Professional README: problem, architecture, lifecycle, setup, security, measured results, limitations
- Architecture + ER diagrams already in docs (keep in sync)
- Screenshots of shell, editor, execution, approvals, eval — real UI
- Clearly documented limitations and optional credentials
- Demo script in README (click-path through the flagship)

**Definition of done**
- A new engineer can clone, `cp .env.example .env`, `docker compose up`, log into the demo workspace, and complete the success path in PRODUCT.md §9 without a live LLM key.
- README has no fake metrics, fake logos, or generic AI marketing copy.

---

## Technical trade-offs

| Choice | Cost | Benefit |
|---|---|---|
| Modular monolith | Future extract is extra work | Transactions, one deploy, honest complexity |
| Postgres for vectors + checkpoints | Not a specialist vector DB | One backup, transactional recovery |
| SSE not WebSockets | Unidirectional | Simpler, replayable, proxy-friendly |
| Interrupt-and-requeue approvals | Extra task hop | No worker held for hours |
| Session cookies not JWT-in-JS | CSRF machinery | XSS cannot steal the session token |
| TestProvider as first-class | Extra fixtures to maintain | CI and local without keys; honest degradation |
| No secrets UI for provider keys | Owners cannot rotate keys in-app | Eliminates a class of secret-exfiltration bugs in v1 |
| Single agent graph | Less "multi-agent" theater | Debuggable, sufficient for the flagship |

## Known limitations (v1)

- No SSO/SAML/OIDC.
- No Kubernetes, no multi-region.
- No real payment processor — sandbox only, labeled.
- No collaborative editing (optimistic lock only).
- No webhook triggers (API + UI only).
- No mobile-first canvas.
- Prompt-injection defenses are mitigations, not guarantees.
- Execution is at-least-once with idempotent side effects, not exactly-once.
- Cost figures are estimates from a static price table.
- MCP surface is one allowlisted integration, not a marketplace.
- Provider keys via environment only.
- LLM-as-judge is supplementary and off in CI.
- Chain-of-thought is not requested or stored; some models' quality may suffer vs. CoT-enabled setups — accepted.

## Progress log

| Phase | Status | Evidence |
|---|---|---|
| Planning docs | Complete | `docs/*.md` |
| 1 Foundation | Complete | FastAPI auth/workspaces, Next shell, compose, CI |
| 2 Workflow platform | Complete | React Flow editor, validation, publish |
| 3 Agent execution | Complete | Interpreter + LangGraph compile, Celery, TestProvider, tools |
| 4 Knowledge and approvals | Complete | hashed embeddings, hybrid search, approval hash bind, SANDBOX refund, MCP allowlist |
| 5 Observability | Complete | events, dashboard metrics from SQL, audit UI, redaction |
| 6 Evaluations | Complete | 31-case dataset, runner, compare endpoint, regression pin |
| 7 Hardening | Complete | RBAC, idempotency, housekeeping beat, benchmarks doc, a11y tokens |
| 8 Portfolio | Complete | README, diagrams in docs, limitations |

After each phase, append the commands run and their outcomes here (or link CI).
