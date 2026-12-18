# AgentOps — Database Design

Status: Draft for implementation approval
Engine: PostgreSQL 16 + pgvector. ORM: SQLAlchemy 2.x (typed, declarative). Migrations: Alembic.

---

## 1. Conventions

- Primary keys: `id UUID DEFAULT gen_random_uuid()`.
- Timestamps: `created_at` / `updated_at` (`timestamptz`, UTC, server defaults) on every table; domain-specific timestamps (`started_at`, `completed_at`, `decided_at`, `expires_at`) where relevant.
- **Workspace ownership**: every domain table carries `workspace_id` (FK, `ON DELETE CASCADE`) and a composite index beginning with `workspace_id`. Repository-layer queries always filter by it (see SECURITY.md §4).
- Enumerations stored as `VARCHAR` + `CHECK` constraints (easier migration than native enums); canonical values listed below.
- Soft deletes are **not** used; deletion semantics are explicit per table. Audit events are append-only.
- Monetary/cost values: `NUMERIC(12,6)` USD estimates. Token counts: `INTEGER`.
- JSON payloads: `JSONB`, always schema-validated at the application layer before write.

Canonical enums:

- `membership.role`: `owner | admin | operator | viewer`
- `workflow_versions.status`: `published | archived`
- `executions.status`: `queued | running | awaiting_approval | completed | failed | cancelled | timed_out`
- `execution_steps.status`: `running | succeeded | failed | skipped`
- `tool_configurations.side_effect`: `read_only | side_effecting | sensitive`
- `approval_requests.status`: `pending | approved | rejected | expired`
- `documents.status`: `pending | processing | ready | failed`
- `evaluation_runs.status`: `queued | running | completed | failed | cancelled`
- Node types (in graph JSON): `trigger | llm_agent | knowledge_retrieval | tool_call | condition | transform | approval | output`

## 2. Entity-relationship diagram

```mermaid
erDiagram
  users ||--o{ sessions : has
  users ||--o{ memberships : has
  workspaces ||--o{ memberships : contains
  workspaces ||--o{ workflows : owns
  workflows ||--o{ workflow_versions : versions
  workflow_versions ||--o{ executions : runs
  workspaces ||--o{ executions : owns
  executions ||--o{ execution_steps : contains
  executions ||--o{ execution_events : emits
  executions ||--o{ tool_invocations : makes
  execution_steps ||--o{ tool_invocations : via
  executions ||--o{ approval_requests : raises
  users ||--o{ approval_requests : decides
  workspaces ||--o{ agent_configurations : owns
  workspaces ||--o{ tool_configurations : owns
  tool_configurations ||--o{ tool_invocations : invoked_as
  workspaces ||--o{ knowledge_bases : owns
  knowledge_bases ||--o{ documents : contains
  documents ||--o{ document_chunks : split_into
  workspaces ||--o{ evaluation_datasets : owns
  evaluation_datasets ||--o{ evaluation_cases : contains
  evaluation_datasets ||--o{ evaluation_runs : evaluated_by
  workflow_versions ||--o{ evaluation_runs : targets
  evaluation_runs ||--o{ evaluation_results : produces
  evaluation_cases ||--o{ evaluation_results : scored_in
  executions ||--o{ model_usage_records : consumes
  workspaces ||--o{ audit_events : records
  workspaces ||--o{ notifications : receives
```

## 3. Table specifications

### 3.1 Identity and tenancy

**users**
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| email | CITEXT UNIQUE NOT NULL | |
| password_hash | TEXT NOT NULL | Argon2id |
| display_name | VARCHAR(120) NOT NULL | |
| is_active | BOOLEAN DEFAULT true | |
| created_at / updated_at | timestamptz | |

**sessions**
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | opaque session token stored as SHA-256 hash in `token_hash` |
| user_id | UUID FK users ON DELETE CASCADE | |
| token_hash | TEXT UNIQUE NOT NULL | never store raw token |
| expires_at | timestamptz NOT NULL | sliding expiry |
| ip_hint / user_agent_hint | TEXT NULL | diagnostics only |

Index: `(user_id, expires_at)`.

**workspaces**: `id`, `name VARCHAR(120)`, `slug VARCHAR(60) UNIQUE`, `created_by FK users`, `is_demo BOOLEAN DEFAULT false` (demo/synthetic data labeling), timestamps.

**memberships**: `id`, `workspace_id FK`, `user_id FK`, `role` (enum above), timestamps. Unique `(workspace_id, user_id)`. Invariant enforced in the service layer + a deferred trigger: a workspace always has ≥ 1 `owner`.

### 3.2 Workflows

**workflows**: `id`, `workspace_id FK`, `name VARCHAR(160)`, `description TEXT`, `draft_graph JSONB` (current editable draft), `draft_updated_by FK users`, `lock_version INTEGER` (optimistic concurrency for editor saves), `archived_at timestamptz NULL`, timestamps. Unique `(workspace_id, name)` where not archived.

**workflow_versions** — immutable after insert (enforced by a `BEFORE UPDATE` trigger permitting only `status` changes `published -> archived`):
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| workflow_id | UUID FK | |
| workspace_id | UUID FK | denormalized for isolation filters |
| version_number | INTEGER NOT NULL | unique `(workflow_id, version_number)` |
| graph | JSONB NOT NULL | validated graph document (nodes, edges, node configs) |
| graph_hash | CHAR(64) NOT NULL | SHA-256 of canonicalized graph; referenced by approvals |
| default_model_config | JSONB | provider/model/temperature/budgets |
| status | enum | `published`, `archived` |
| published_by | UUID FK users | |
| created_at | timestamptz | |

**agent_configurations**: reusable agent presets — `id`, `workspace_id FK`, `name`, `provider VARCHAR(40)`, `model VARCHAR(120)`, `temperature NUMERIC(3,2)`, `max_output_tokens INTEGER`, `system_prompt TEXT`, `fallback_policy JSONB`, timestamps. Node configs may embed these values inline or reference a preset; the published version snapshots resolved values into `graph` so runs never depend on mutable presets.

### 3.3 Execution

**executions**
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| workspace_id | UUID FK | |
| workflow_version_id | UUID FK workflow_versions | immutable reference |
| status | enum | state machine in ARCHITECTURE.md §5.2 |
| trigger_input | JSONB | validated, sanitized |
| output | JSONB NULL | final output node payload |
| error | JSONB NULL | structured `{code, message, node_id}` |
| current_node_id | VARCHAR(64) NULL | |
| idempotency_key | VARCHAR(128) NULL | client-supplied; unique `(workspace_id, idempotency_key)` |
| cancel_requested_at | timestamptz NULL | cooperative cancellation flag |
| deadline_at | timestamptz | execution timeout sweep target |
| started_at / completed_at | timestamptz NULL | |
| total_input_tokens / total_output_tokens | INTEGER DEFAULT 0 | |
| total_cost_estimate | NUMERIC(12,6) DEFAULT 0 | |
| step_count | INTEGER DEFAULT 0 | max-steps budget enforcement |
| created_by | UUID FK users | |
| created_at / updated_at | timestamptz | |

Indexes: `(workspace_id, status, created_at DESC)`, `(workspace_id, workflow_version_id, created_at DESC)`, partial index on `status IN ('queued','running','awaiting_approval')` for sweeps.

**execution_steps**: one row per node execution attempt group — `id`, `execution_id FK`, `workspace_id`, `node_id VARCHAR(64)`, `node_type`, `status` (enum), `attempt INTEGER DEFAULT 1`, `input JSONB` (sanitized), `output JSONB` (sanitized), `error JSONB NULL`, `input_tokens/output_tokens INTEGER`, `cost_estimate NUMERIC(12,6)`, `started_at`, `completed_at`, `duration_ms INTEGER`. Unique `(execution_id, node_id, attempt)`. Index `(execution_id, started_at)`.

**execution_events** — append-only, the SSE source of truth:
`id BIGSERIAL PK` (monotonic for `Last-Event-ID` replay), `execution_id FK`, `workspace_id`, `sequence INTEGER` (per-execution, unique `(execution_id, sequence)`), `event_type VARCHAR(48)` (`execution.queued`, `node.started`, `node.completed`, `node.failed`, `tool.invoked`, `tool.succeeded`, `tool.failed`, `retrieval.completed`, `approval.requested`, `approval.decided`, `model.usage`, `execution.status_changed`, …), `payload JSONB` (sanitized), `created_at`. Index `(execution_id, sequence)`.

**tool_invocations**
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| workspace_id / execution_id / execution_step_id | FKs | |
| tool_configuration_id | UUID FK NULL | NULL for built-ins invoked by name |
| tool_name | VARCHAR(80) NOT NULL | |
| arguments | JSONB | schema-validated, sanitized |
| result | JSONB NULL | sanitized |
| status | VARCHAR(16) | `succeeded | failed | timed_out` |
| side_effect | enum | snapshot of classification at invocation time |
| idempotency_key | VARCHAR(160) NOT NULL | **UNIQUE** — the duplicate-side-effect guard |
| attempt | INTEGER | |
| duration_ms | INTEGER | |
| created_at | timestamptz | |

The unique `idempotency_key` (deterministically derived: `execution_id:node_id:payload_hash`) means a replayed step's `INSERT` conflicts; the engine then reads the prior result instead of re-invoking. This is the core at-least-once → effectively-once mechanism.

**tool_configurations**: workspace-enabled tools — `id`, `workspace_id`, `tool_name`, `display_name`, `enabled BOOLEAN`, `config JSONB` (e.g. MCP endpoint from allowlist), `credential_ref VARCHAR(120) NULL` (name of server-side env secret; **never** the secret itself), `timeout_ms`, `retry_policy JSONB`, `side_effect` enum, `requires_approval BOOLEAN`, timestamps. Unique `(workspace_id, tool_name)`.

### 3.4 Approvals

**approval_requests**
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| workspace_id / execution_id | FKs | |
| node_id | VARCHAR(64) | |
| tool_name | VARCHAR(80) | requested action |
| action_payload | JSONB | exact tool arguments shown to approver |
| payload_hash | CHAR(64) | SHA-256 of canonicalized payload + workflow_version_id |
| workflow_version_id | UUID FK | binding target |
| risk_level | VARCHAR(16) | `low | medium | high` |
| evidence | JSONB | citations, transaction summary shown to approver |
| expected_side_effects | TEXT | human-readable |
| status | enum | `pending | approved | rejected | expired` |
| decided_by | UUID FK users NULL | |
| decision_reason | TEXT NULL | |
| requested_at / decided_at / expires_at | timestamptz | |

Partial unique index: one `pending` request per `(execution_id, node_id)`. Decision is a guarded transition `pending -> approved|rejected` in a transaction (`SELECT ... FOR UPDATE`), preventing double decisions.

### 3.5 Knowledge

**knowledge_bases**: `id`, `workspace_id`, `name`, `description`, `embedding_model VARCHAR(120)`, `embedding_dimensions INTEGER`, timestamps. Unique `(workspace_id, name)`.

**documents**: `id`, `workspace_id`, `knowledge_base_id FK`, `filename`, `content_type VARCHAR(100)` (allowlist: `application/pdf`, `text/plain`, `text/markdown`), `size_bytes INTEGER`, `storage_path TEXT` (server-side blob dir; never client-controlled), `status` enum, `failure_reason TEXT NULL`, `chunk_count INTEGER`, `uploaded_by FK users`, timestamps.

**document_chunks**: `id`, `workspace_id`, `document_id FK ON DELETE CASCADE`, `knowledge_base_id FK` (denormalized for retrieval filters), `chunk_index INTEGER`, `content TEXT`, `metadata JSONB` (page, section), `embedding vector(1536)` (dimension per KB config), `content_tsv tsvector` (generated column). Unique `(document_id, chunk_index)`.
Indexes: HNSW on `embedding` (`vector_cosine_ops`), GIN on `content_tsv`, `(knowledge_base_id)`.

### 3.6 Evaluation

**evaluation_datasets**: `id`, `workspace_id`, `name`, `description`, `workflow_id FK NULL` (intended target), timestamps. Unique `(workspace_id, name)`.

**evaluation_cases**: `id`, `workspace_id`, `dataset_id FK`, `name`, `category VARCHAR(24)` (`normal | ambiguous | adversarial | failure`), `input JSONB`, `expected JSONB` (expected classification, tool selection, resolution type, citation requirements…), `assertions JSONB` (list of deterministic checks + optional judge rubric), timestamps. Unique `(dataset_id, name)`.

**evaluation_runs**: `id`, `workspace_id`, `dataset_id FK`, `workflow_version_id FK`, `model_config_override JSONB NULL`, `status` enum, `summary JSONB NULL` (aggregate scores, pass rate, latency/tokens/cost stats), `started_at/completed_at`, `created_by`, timestamps.

**evaluation_results**: `id`, `workspace_id`, `run_id FK`, `case_id FK`, `execution_id FK NULL` (the actual run trace), `passed BOOLEAN`, `scores JSONB` (per-assertion outcomes: deterministic results + judge scores with judge model recorded), `latency_ms INTEGER`, `input_tokens/output_tokens INTEGER`, `cost_estimate NUMERIC(12,6)`, `error JSONB NULL`, timestamps. Unique `(run_id, case_id)`.

### 3.7 Accounting, audit, notifications

**model_usage_records**: `id`, `workspace_id`, `execution_id FK NULL`, `evaluation_run_id FK NULL`, `provider`, `model`, `purpose VARCHAR(24)` (`agent | embedding | rerank | judge`), `input_tokens`, `output_tokens`, `cost_estimate`, `latency_ms`, `created_at`. Index `(workspace_id, created_at)`, `(execution_id)`.

**audit_events** — append-only (no UPDATE/DELETE grants): `id BIGSERIAL`, `workspace_id`, `actor_user_id FK NULL` (NULL = system), `action VARCHAR(64)` (`workspace.member_added`, `workflow.published`, `execution.cancelled`, `approval.approved`, `approval.rejected`, `tool.sensitive_executed`, `auth.login_failed`, …), `resource_type VARCHAR(40)`, `resource_id UUID`, `detail JSONB` (sanitized), `created_at`. Index `(workspace_id, created_at DESC)`.

**notifications**: `id`, `workspace_id`, `user_id FK`, `type VARCHAR(40)` (`approval.requested`, `execution.failed`, `document.failed`, …), `payload JSONB`, `read_at timestamptz NULL`, `created_at`. Index `(user_id, read_at, created_at DESC)`.

### 3.8 LangGraph checkpoints

LangGraph's Postgres checkpointer tables (`checkpoints`, `checkpoint_writes`, `checkpoint_blobs`) live in a dedicated schema `langgraph`, created by Alembic alongside domain tables so one migration history governs everything. Thread ID = execution ID. Checkpoints for terminal executions are pruned by a housekeeping task after a retention window (default 30 days).

## 4. Transactional integrity rules

| Operation | Transaction contents |
|---|---|
| Create execution | INSERT `executions` (queued) + INSERT `execution_events` (execution.queued) + audit event; Celery enqueue happens **after commit** (on-commit hook) so a task never references an uncommitted row |
| Claim execution | `UPDATE executions SET status='running' WHERE id=:id AND status='queued'` — zero rows = duplicate delivery, exit |
| Node completion | INSERT/UPDATE `execution_steps` + events + usage records + checkpoint write |
| Request approval | INSERT `approval_requests` + status `running -> awaiting_approval` + event + notification, atomically |
| Decide approval | `SELECT ... FOR UPDATE` on request; verify `pending` and not expired; verify payload hash; UPDATE decision + status `awaiting_approval -> running` + audit + event; re-enqueue after commit |
| Side-effecting tool | INSERT `tool_invocations` with unique idempotency key **before** invoking; on conflict, read existing result |
| Publish version | Validate graph; `SELECT ... FOR UPDATE` on workflow; next `version_number`; INSERT immutable version + audit |

## 5. Migration and seed strategy

- Alembic migrations are the only schema source; `alembic upgrade head` runs in compose startup and CI. Autogenerate is reviewed by hand — no blind autogen commits.
- Extensions enabled in migration 0001: `pgcrypto` (gen_random_uuid), `citext`, `vector`.
- `scripts/seed_demo.py` creates a demo workspace (`is_demo=true`) with synthetic users, the flagship support workflow (draft + published v1), sample policy documents, sandbox customers/transactions, and the ≥ 30-case evaluation dataset. All demo entities are labeled `[DEMO]`/`SANDBOX` in user-visible names.
- Backup/recovery guidance (pg_dump of the single database covers domain data, checkpoints and embeddings together) is documented in the deployment section of the README at Phase 7.
