# AgentOps — Product Requirements Document

Status: Draft for implementation approval
Owner: Engineering
Last updated: 2026-12-19

---

## 1. Vision

AgentOps is an enterprise platform for designing, executing, monitoring and evaluating AI-powered business workflows. It combines deterministic business logic with LLM reasoning, tool execution, retrieval-augmented generation (RAG) and human approval in a single, auditable system.

The core value proposition is **reliable, observable and controllable AI automation**:

- **Reliable** — executions are persistent, resumable, idempotent and survive worker crashes without corrupting state or duplicating side effects.
- **Observable** — every agent decision, tool call, retrieval and approval is recorded as a structured, queryable event with token and cost accounting.
- **Controllable** — sensitive actions pause for human approval bound to the exact action payload; authorization is enforced server-side at every layer.

AgentOps is *not* a chat application, a prompt playground, or a generic automation tool with an LLM bolted on. It is operational infrastructure for teams that want LLM-driven workflows they can trust in production.

## 2. Problem statement

Teams adopting LLM automation today face three recurring failures:

1. **Opacity.** When an agent misbehaves, there is no execution trace tying model calls, tool invocations and retrieved evidence to the final outcome. Debugging is guesswork.
2. **Uncontrolled side effects.** Agents issue refunds, send emails and mutate records with no approval gate, no idempotency and no audit trail.
3. **Unmeasured quality.** Nobody knows whether version N of a workflow is better than version N-1, because there is no reproducible evaluation dataset or regression suite.

AgentOps addresses all three with versioned workflow definitions, checkpointed execution, a typed tool registry with approval gates, full execution tracing and an evaluation laboratory.

## 3. Personas

| Persona | Role in product | Primary goals | Representative tasks |
|---|---|---|---|
| **Workspace Owner** (e.g. Head of Support Ops) | `owner` | Accountability for automation outcomes and spend | Create workspace, manage billing-relevant budgets, assign roles, review audit history |
| **Automation Engineer** (e.g. Applied AI engineer) | `admin` | Build and maintain trustworthy workflows | Design workflows in the editor, configure agents/tools/models, publish versions, run evaluations, investigate failures |
| **Operations Agent** (e.g. Support team lead) | `operator` | Keep the queue moving safely | Trigger executions, watch live runs, approve/reject refund requests, escalate failures |
| **Auditor / Analyst** (e.g. Compliance, finance) | `viewer` | Verify what happened and what it cost | Inspect execution traces, read audit events, review cost and token reports |

Role capabilities are specified precisely in the RBAC matrix in [SECURITY.md](./SECURITY.md).

## 4. Primary use cases

1. Create a workspace and invite members with scoped roles.
2. Upload policy documents into a workspace knowledge base; track ingestion status.
3. Design a workflow in a visual node editor; validate and save drafts.
4. Publish an immutable workflow version.
5. Execute a published workflow asynchronously with an input payload.
6. Watch live execution progress (node states, events, tokens, cost) via streaming updates.
7. Receive an approval request for a sensitive action; approve or reject with a reason.
8. Resume the paused execution from its checkpoint after approval.
9. Investigate a failed execution: timeline, step inputs/outputs, errors, retries, citations.
10. Build an evaluation dataset and run it against two workflow versions to compare quality, latency and cost.
11. Review the audit log of every security-relevant action in the workspace.

## 5. Flagship workflow — customer support payment triage

A customer submits a support request about a failed payment. The published workflow executes the following steps:

| # | Step | Node type | Logic type |
|---|---|---|---|
| 1 | Receive and validate request payload | `trigger` | Deterministic (Zod/Pydantic schema) |
| 2 | Classify ticket category | `llm_agent` | LLM, structured output |
| 3 | Determine intent and priority | `llm_agent` (same node as 2 — one structured call) | LLM, structured output |
| 4 | Retrieve relevant refund/payment policies | `knowledge_retrieval` | Hybrid RAG with citations |
| 5 | Query transaction service for the payment record | `tool_call` (`transaction_lookup`) | Deterministic tool |
| 6 | Validate retrieved transaction data | `transform` | Deterministic validation |
| 7 | Determine resolution (refund / retry advice / escalate) | `llm_agent` + `condition` | LLM proposes, deterministic rules bound it |
| 8 | Generate structured proposed action | `llm_agent` | LLM, structured output validated against tool schema |
| 9 | Human approval if action is a refund or otherwise sensitive | `approval` | Deterministic gate on tool side-effect class |
| 10 | Execute approved action via sandbox transaction service | `tool_call` (`sandbox_refund_execute`) | Deterministic tool, idempotency key |
| 11 | Generate customer response citing policy sources | `llm_agent` | LLM with citation constraints |
| 12 | Record events, audit entries, cost records | built into engine | Deterministic |

The transaction/refund service is a **clearly labeled sandbox**. It simulates a payment provider with synthetic data and never touches real money. The UI and API mark it `SANDBOX` everywhere it appears.

### 5.1 Required failure handling

The flagship workflow must handle, without corrupting state:

- **Missing information** — payload fails validation at step 1 → execution fails fast with a structured error; no LLM calls made.
- **Ambiguous request** — classifier yields low-confidence / `unknown` category → route to human escalation output instead of guessing.
- **Transaction not found / invalid tool response** — tool output fails schema validation → bounded retry, then route to escalation branch.
- **Transaction service outage** — tool timeout/5xx → exponential backoff with bounded retries → execution `failed` with actionable error detail.
- **Rejected approval** — execution resumes down the rejection branch; generates a "cannot process" customer response; records the rejection reason.
- **Approval expiry** — approval requests expire after a configurable TTL → execution transitions to `timed_out`.
- **Worker crash mid-run** — execution resumes from the last persisted LangGraph checkpoint; side-effecting steps are idempotent so recovery cannot double-refund.
- **Budget exhaustion** — token/cost/step budgets exceeded → execution stops as `failed` with budget-exceeded error; partial results preserved.
- **Cancellation** — user cancels a queued or running execution → cooperative cancellation at the next node boundary; state recorded as `cancelled`.

### 5.2 Additional workflow templates (post-flagship)

Invoice processing and approval, IT incident triage, employee onboarding, document verification, lead qualification. These are **explicitly deferred** until the flagship workflow is complete, tested and evaluated. They reuse the same node types and tool registry; no new engine capabilities are planned for them.

## 6. Functional requirements

### FR-1 Authentication and workspaces
- Email/password authentication with secure session management (httpOnly cookies, CSRF protection).
- Workspace creation; every domain object belongs to exactly one workspace.
- Memberships with roles `owner`, `admin`, `operator`, `viewer`; authorization enforced in the API layer (never only in the UI).

### FR-2 Workflow builder
- Node-based editor (React Flow) with node types: `trigger`, `llm_agent`, `knowledge_retrieval`, `tool_call`, `condition`, `transform`, `approval`, `output`.
- Add/remove/connect nodes; configure node properties in an inspector panel.
- Validation: unsupported cycles, disconnected required nodes, missing configuration, incompatible input/output schemas.
- Draft saving; publishing creates an **immutable** workflow version. Executions always reference a published version.
- Zoom, pan, minimap, keyboard shortcuts, undo/redo.

### FR-3 Execution engine
- Asynchronous execution via Celery workers; never inside the HTTP request lifecycle.
- Execution states: `queued`, `running`, `awaiting_approval`, `completed`, `failed`, `cancelled`, `timed_out`.
- LangGraph checkpointing to PostgreSQL; interrupt for approval; resumption; bounded retries; timeouts; max-step, token and cost budgets; cancellation.
- At-least-once queue semantics with application-level idempotency. No exactly-once claims.

### FR-4 Tool registry
- Typed registry: name, description, JSON Schema input/output, authorization requirements, timeout, retry policy, side-effect classification (`read_only`, `side_effecting`, `sensitive`), approval requirement.
- Initial tools: `knowledge_search`, `customer_lookup`, `transaction_lookup`, `ticket_create`, `ticket_update`, `sandbox_refund_execute`, `notification_dispatch`.
- At least one working MCP integration.
- LLM-generated arguments validated against the input schema before execution. Idempotency keys for side-effecting operations.

### FR-5 Knowledge base and RAG
- Workspace-scoped knowledge bases; PDF and text uploads; asynchronous ingestion (parse → chunk → embed) with visible status and failure messages.
- Hybrid retrieval (pgvector similarity + keyword full-text), reranking, source citations in agent outputs.
- Retrieved content treated as untrusted data; indirect prompt-injection safeguards.

### FR-6 Approval center
- Inbox showing: requested action, execution context, evidence, risk classification, exact tool arguments, expected side effects, timestamps, expiration.
- Approve/reject with reason; decision bound to the exact action payload hash and workflow version. Approved actions cannot be modified afterward.
- Execution resumes from its persisted checkpoint after decision.

### FR-7 Execution monitoring
- Execution explorer with filters; execution detail page with chronological timeline, graph view, step inspector, structured JSON viewer, errors, retries, citations, token/cost metrics.
- Live updates via Server-Sent Events.
- No private model chain-of-thought is requested, stored, or displayed — only structured decisions and observable events.

### FR-8 Evaluation laboratory
- Datasets of test cases (inputs, expected outputs, criteria); ≥ 30 reproducible support-workflow cases covering normal, ambiguous, adversarial and failure scenarios.
- Deterministic assertions first (structured-output validity, tool selection/arguments, citation presence, policy compliance rules, latency, tokens, cost); LLM-as-judge only as a supplement, never ground truth.
- Version-vs-version and model-configuration comparison; regression testing for agent behavior.

### FR-9 Model provider management
- Provider abstraction: Anthropic, OpenAI, Gemini, OpenAI-compatible/local, plus a **deterministic test provider** for development and CI (no API keys required).
- Per-workflow / per-node model configuration: model, temperature, max output tokens, budgets.
- Explicit fallback policies; never silently substitute models with different capabilities or data-handling expectations. Credentials server-side only.

### FR-10 Observability and audit
- Structured logs with correlation IDs; metrics for latency, failure rates, queue wait, retries, tokens, cost, approval wait time.
- Append-only audit events for security-relevant actions.
- Health (`/healthz`) and readiness (`/readyz`) endpoints.

## 7. Non-functional requirements

| Category | Requirement |
|---|---|
| **Reliability** | Worker crash mid-execution must not corrupt state or duplicate side effects; recovery resumes from last checkpoint. Duplicate queue delivery must be a no-op for already-processed steps. |
| **Consistency** | Execution state transitions occur in database transactions; approval decisions are serialized (no double-decide). |
| **Security** | Workspace isolation on every query; server-side RBAC; validated tool arguments; secrets never sent to the client; see [SECURITY.md](./SECURITY.md). |
| **Performance** | Interactive API reads p95 < 300 ms locally; SSE event delivery < 2 s from event creation; editor interactions at 60 fps on workflows ≤ 100 nodes. Benchmarks measured, not claimed — see [TESTING.md](./TESTING.md). |
| **Cost control** | Per-execution token and cost budgets enforced by the engine; per-model usage records for reporting. |
| **Operability** | Single `docker compose up` for local development; deterministic test provider means no paid services required locally or in CI. |
| **Accessibility** | Keyboard navigation, focus states, accessible contrast, reduced-motion support. |
| **Auditability** | Every approval, publish, role change, credential change and sensitive tool execution produces an immutable audit event. |

## 8. Explicit scope cuts (removed complexity)

The following are intentionally **out of scope** for the initial product. Each cut is recorded so it is a decision, not an omission:

| Cut | Rationale |
|---|---|
| Kubernetes, service mesh, microservices | Modular monolith + Celery workers covers the scale target; the module boundaries keep extraction possible later. |
| Additional databases (Mongo, Elasticsearch, dedicated vector DB) | PostgreSQL + pgvector + full-text search covers relational, vector and keyword needs with one operational surface. |
| SSO / SAML / OIDC | Email/password with strong session management is sufficient for the demo target; the auth module is isolated so SSO can be added behind it. |
| Multi-region, horizontal API autoscaling | Not needed; documented as a production consideration only. |
| Billing/payments for the platform itself | Cost *tracking* is in scope; charging customers is not. |
| Real payment-provider integration | Sandbox transaction service only, clearly labeled. Never simulate real financial execution. |
| Marketplace / plugin system for tools | Typed in-code registry + one MCP integration demonstrates the extension point without a distribution system. |
| Realtime collaborative editing of workflows | Single-editor with optimistic locking (version check on save) is sufficient; CRDTs are unjustified complexity. |
| Mobile-first UI | Desktop-first operational tool; layouts remain responsive but phone UX is not a design target. |
| Multi-agent swarms | One orchestrated agent graph per workflow. Additional agents only if a measurable benefit is demonstrated. |
| Webhooks / external triggers beyond API + manual | API-triggered and manually-triggered executions cover the flagship; webhook triggers are roadmap material. |

## 9. Success criteria (definition of done for the product)

AgentOps is complete when a user can: create a workspace, upload policy documents, design the support workflow, publish it, execute it using an actual LLM (or the deterministic test provider), retrieve policy evidence with citations, invoke validated tools, pause for human approval, resume execution, inspect the full execution trace, and evaluate the workflow against a reproducible ≥ 30-case dataset — and the application survives ordinary failure scenarios (crashes, retries, duplicate delivery, rejected approvals, timeouts) without corrupting execution state or duplicating sensitive operations.

Phase-level definitions of done live in [ROADMAP.md](./ROADMAP.md).
