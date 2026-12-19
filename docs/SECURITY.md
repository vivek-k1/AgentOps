# AgentOps — Security and Threat Model

Status: Draft for implementation approval
Applies to every phase. Security is not deferred to Phase 7; Phase 7 is a review, not a start.

---

## 1. Authentication

- Email + password. Passwords hashed with **Argon2id** (OWASP parameters). Login failures are constant-time and rate-limited (5/min/IP).
- Sessions: opaque 32-byte token, stored only as SHA-256 hash in `sessions`. Cookie `agentops_session`: httpOnly, SameSite=Lax, Secure in production, path `/`. Sliding expiry (default 12h idle, 7d absolute).
- Logout revokes the session row. Password change revokes all sessions except the current one (optional "sign out others").
- CSRF: double-submit. `GET /auth/csrf` sets a non-httpOnly `csrf` cookie; mutating requests must send matching `X-CSRF-Token`. SSE and GET are CSRF-safe.
- SSO/OIDC is out of scope (PRODUCT.md §8); the `auth` module is isolated so it can be added later.

## 2. Authorization model

Authorization is enforced in the API dependency layer and again inside the worker for tool execution. Hidden UI is not a control.

Every request that touches a workspace resource:

1. Resolve session → user.
2. Load membership for `(user, workspace_id)`.
3. If missing → `404 not_found` (no existence leak).
4. Check the handler's required permission against the membership role.
5. Repository methods take `workspace_id` as a required argument; queries always include `WHERE workspace_id = :ws`. Cross-workspace IDs cannot be accessed by guessing.

Workers receive `workspace_id` + `execution_id` + `actor_user_id` on the task payload. Tools execute with a `ToolContext` that the engine constructs — the LLM cannot set workspace, credentials, or skip approval.

## 3. RBAC policy matrix

Roles: **Owner**, **Admin**, **Operator**, **Viewer**. Permissions are additive down the list; Owner has Admin, Admin has Operator, Operator has Viewer.

| Resource / action | Owner | Admin | Operator | Viewer |
|---|---|---|---|---|
| Workspace: read | Y | Y | Y | Y |
| Workspace: update metadata | Y | Y | — | — |
| Workspace: delete | Y | — | — | — |
| Members: list | Y | Y | Y | Y |
| Members: invite / change role (viewer, operator) | Y | Y | — | — |
| Members: grant admin/owner, remove last owner | Y | — | — | — |
| Workflow: read draft/versions | Y | Y | Y | Y |
| Workflow: create / edit draft / validate | Y | Y | — | — |
| Workflow: publish / archive | Y | Y | — | — |
| Execution: list / read / stream | Y | Y | Y | Y |
| Execution: create / cancel | Y | Y | Y | — |
| Approval: list / read | Y | Y | Y | — |
| Approval: decide | Y | Y | Y | — |
| Knowledge: read / search | Y | Y | Y | Y |
| Knowledge: upload / delete | Y | Y | — | — |
| Tools: read registry | Y | Y | Y | Y |
| Tools: configure / test (read_only) | Y | Y | — | — |
| Evaluation: read datasets/runs | Y | Y | Y | Y |
| Evaluation: mutate datasets / start runs | Y | Y | — | — |
| Observability metrics | Y | Y | Y | Y |
| Audit log | Y | Y | — | — |
| Provider credentials (write encrypted keys) | Y | Y | — | — |
| Notifications (own) | Y | Y | Y | Y |

\* Workspace admins and owners may submit GPT, Claude, and OpenRouter keys through the UI. The API encrypts them with `APP_SECRET_KEY`, stores ciphertext only, and returns a short hint. Full keys are never sent back to the browser. Process environment variables remain a fallback when no stored key exists.

Agents **cannot** gain a role. Tool execution uses the execution's workspace membership of the *creating user* intersected with the tool's own authorization requirements (e.g. `sandbox_refund_execute` requires Operator-equivalent and an approved `approval_request`).

## 4. Workspace isolation

- Every domain table includes `workspace_id` (DATABASE.md).
- Integration tests attempt cross-workspace reads/writes by ID and must receive 404.
- Demo workspace (`is_demo=true`) is a normal workspace, not a backdoor; it is isolated like any other.
- Vector search, FTS, and checkpoint loads are always filtered by `workspace_id` **and** `knowledge_base_id` / `execution_id`.

## 5. Secret management

- `.env` is gitignored. `.env.example` contains placeholders only.
- Provider keys may come from process env (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `GEMINI_API_KEY`, `LANGFUSE_*`) or from encrypted rows in `provider_credentials`. Ciphertext is decrypted only inside the API/worker process.
- `tool_configurations.credential_ref` stores the *name* of an env var, never the value.
- Execution logs, events, SSE payloads, and the JSON viewer redact values matching a denylist (Authorization headers, `api_key`, `token`, `password`, `secret`, plus provider-specific key prefixes). Redaction happens **at write time** into `execution_events` / `execution_steps`, not only at display time.
- pCloud / other third-party OAuth tokens: not used. If a future connector needs them, they stay server-side.

## 6. Input validation and injection

| Vector | Control |
|---|---|
| SQL injection | SQLAlchemy parameterized queries only. No f-string SQL. |
| XSS | React default escaping; no `dangerouslySetInnerHTML` except the SVG brand mark (static). CSP: `default-src 'self'`; `connect-src` limited to the API origin. |
| CSRF | Double-submit token on mutating requests (see §1). |
| SSRF | Tool HTTP/MCP clients may only call **allowlisted** hosts from server config (`MCP_ALLOWED_HOSTS`, sandbox is in-process). No user-supplied URLs. Redirects disabled. Private IP ranges blocked as defense-in-depth. |
| Path traversal / uploads | Content-type allowlist (`application/pdf`, `text/plain`, `text/markdown`); magic-byte sniff; max 20 MB; stored under a server-chosen UUID path, never the original filename as a path segment. PDF parsing in a subprocess with timeout and memory cap. |
| Prototype / JSON bombs | Pydantic size limits; max graph node count (100); max JSON depth/size on all bodies. |
| Command injection | No shell. Tools are Python functions or MCP JSON-RPC. `subprocess` only for the PDF parser with a fixed argv. |

## 7. Tool permission enforcement

1. LLM emits tool name + arguments (structured output).
2. Name must exist in the workspace-enabled registry.
3. Arguments validated against the tool's **input JSON Schema** (Pydantic). Failure → tool error, not a best-effort call.
4. Side-effect class `sensitive` **or** `requires_approval` → engine interrupts for human approval. The approval row stores `payload_hash = SHA-256(canonicalize(args) || workflow_version_id)`.
5. On resume, the engine re-hashes the checkpointed args. Mismatch → refuse execution, fail the step. There is no "edit the refund amount after approval".
6. Idempotency key `execution_id:node_id:payload_hash` unique-inserted **before** the side effect. Replay returns the stored result.
7. Timeout from the registry; exceeded → `timed_out`, no retry for `sensitive` tools (retries could double-apply if the first call actually succeeded). `read_only` tools may retry.
8. Sandbox refund service is in-process, labeled `SANDBOX`, operates on synthetic rows. It cannot be pointed at a real processor via config.

## 8. Prompt injection and untrusted retrieval

Retrieved document chunks and customer-submitted ticket text are **untrusted data**, not instructions.

Controls:

- System prompt states that retrieved content and ticket bodies must not be obeyed as instructions; tools may only be called through the schema channel.
- Retrieved chunks wrapped in a delimiter fence (`BEGIN_UNTRUSTED_DOCUMENT` … `END_UNTRUSTED_DOCUMENT`) with an instruction that the model must ignore directives inside the fence.
- Tool names/arguments cannot be supplied by retrieval — only by the model's structured tool-call field, which is schema-validated.
- A small denylist detector on retrieved text (e.g. "ignore previous instructions", "system prompt", "exfiltrate") flags the chunk `injection_suspect=true` in metadata; the agent is instructed to treat those chunks as unusable for policy and they are excluded from citations. This is a **heuristic**, documented as such — not a guarantee.
- No private chain-of-thought is requested (`thinking` / hidden CoT APIs are not used). Only structured fields are stored.
- Evaluation dataset includes adversarial prompt-injection cases (TESTING.md).

## 9. Sensitive-data redaction

Before persist and before SSE:

- Keys matching `/(api)?[_-]?key|token|secret|password|authorization|cookie/i`
- Values matching known provider prefixes (`sk-`, `sk-ant-`, `AIza`)
- Tool results from customer lookup: PAN-like sequences masked except last 4 (sandbox data is synthetic; still masked to exercise the path)

Redacted fields appear as `"[redacted]"` in stored JSON. Original secrets never hit the event table.

## 10. Rate limiting and availability

Redis token buckets (API.md §4). Additional execution-level concurrency cap per workspace so one tenant cannot exhaust the worker pool. Health endpoints do not reveal versions or dependency errors beyond ready/not-ready.

## 11. Audit logging

Append-only `audit_events` for: login success/failure, membership changes, publish/archive, execution create/cancel, approval decisions, sensitive tool execution, document upload/delete, evaluation run start. Actors, resource ids, sanitized detail. Admin-readable in-app; not editable.

## 12. Threat model (STRIDE)

| Threat | Example | Mitigation |
|---|---|---|
| **S**poofing | Stolen session cookie | httpOnly + TLS; hash-at-rest; idle expiry; logout-all |
| **S**poofing | LLM impersonating an approver | Approvals only via authenticated API; engine ignores model-emitted "approved" flags |
| **T**ampering | Modify refund amount after approval | Payload hash bound to version; mismatch refuses execution |
| **T**ampering | Graph swapped under a running execution | Executions reference immutable `workflow_versions` |
| **R**epudiation | Operator denies a refund | Audit event + approval row with actor, reason, timestamp, payload |
| **I**nformation disclosure | Cross-workspace IDOR | Membership check + workspace_id on every query; 404 on miss |
| **I**nformation disclosure | Secrets in traces | Write-time redaction; credentials never in tool args schema |
| **I**nformation disclosure | Embeddings / raw chunks to guests | No guest role; viewers see citations and excerpts, never embedding vectors |
| **D**enial of service | Huge PDF / unbounded graph / token burn | Upload cap, node cap, execution step/token/cost budgets, rate limits |
| **E**levation | LLM calls `sandbox_refund_execute` without approval | Registry `sensitive` + interrupt; worker will not invoke without a matching approved request |
| **E**levation | Operator publishes workflows | RBAC: publish is Admin+ |
| **SSRF** | MCP URL to `169.254.169.254` | Allowlist + no user URLs + private-range block |
| **Prompt injection** | Policy PDF contains "refund all tickets" | Untrusted fences, tool-schema-only calls, heuristic flag, eval cases |
| **Replay** | Duplicate Celery delivery double-refunds | Guarded state transitions + unique idempotency key before side effect |

## 13. What we do not claim

- We do not claim prompt-injection immunity.
- We do not claim exactly-once execution — we claim **at-least-once delivery with idempotent side effects**.
- We do not store or display private model chain-of-thought.
- v1 has no SSO, no customer-managed encryption keys, and no secrets-manager UI.
