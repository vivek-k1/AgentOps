# AgentOps — Design System

Status: Draft for implementation approval
Visual direction: precision, control, reliability, intelligence. Restrained, technical, editorial — not decorative.

References used as *principles*, not as visual copies: Linear (typography, density, hierarchy), Vercel (developer dashboards), n8n (workflow canvas interaction), LangSmith (execution tracing), Retool (operational interfaces).

---

## 1. Brand

**Name:** AgentOps

**Mark:** Original geometric SVG — a square rotated 0° (the "frame") containing a 3×3 grid of dots with the center and lower-right dots connected by two orthogonal segments forming an **L-shaped control path**. The mark reads as a controlled graph node, not a generic spark/brain. Stroke-only at 1.5px, `currentColor`, 24×24 viewBox. Used at 16/20/24px in the shell; never as a hero illustration.

**Wordmark:** "AgentOps" in Geist/Inter Medium, tracking -0.02em. Mark + wordmark sit in the nav header with 8px gap.

Do not add slogans, taglines, or decorative lockups inside the authenticated app.

## 2. Color tokens

CSS custom properties on `:root` (light) and `[data-theme="dark"]`. Accent is indigo, used sparingly (focus rings, primary actions, active nav, live-run highlight). Surfaces are graphite/slate, not purple.

### Dark (default)

| Token | Hex | Use |
|---|---|---|
| `--bg-app` | `#0B0D10` | Application background |
| `--bg-surface` | `#111418` | Primary surface (nav, tables, editor canvas surround) |
| `--bg-elevated` | `#181C22` | Elevated surface (inspector, dropdowns, command palette, modals) |
| `--bg-hover` | `#1E232B` | Row/item hover |
| `--border` | `#282D35` | Default border |
| `--border-strong` | `#3A4150` | Active/selected border |
| `--text-primary` | `#F0F2F5` | Primary text |
| `--text-secondary` | `#A0A7B2` | Secondary text, labels |
| `--text-muted` | `#697280` | Muted / timestamps / hints |
| `--accent` | `#818CF8` | Accent (indigo) |
| `--accent-subtle` | `#818CF814` | Accent wash (selected nav, live node) |
| `--success` | `#34D399` | Success / completed |
| `--warning` | `#FBBF24` | Warning / awaiting approval |
| `--error` | `#F87171` | Error / failed |
| `--info` | `#7DD3FC` | Informational (queued) — used only as a status hue, not a second accent |

### Light

| Token | Hex | Use |
|---|---|---|
| `--bg-app` | `#F4F5F7` | Application background |
| `--bg-surface` | `#FFFFFF` | Primary surface |
| `--bg-elevated` | `#FFFFFF` | Elevated (border + 1-level shadow does the work) |
| `--bg-hover` | `#EEF0F3` | Hover |
| `--border` | `#E2E5EA` | Default border |
| `--border-strong` | `#C5CAD3` | Active/selected |
| `--text-primary` | `#111418` | Primary text |
| `--text-secondary` | `#5B6470` | Secondary |
| `--text-muted` | `#8A93A0` | Muted |
| `--accent` | `#4F46E5` | Slightly deeper indigo for contrast on white |
| `--accent-subtle` | `#4F46E512` | Accent wash |
| `--success` | `#059669` | |
| `--warning` | `#D97706` | |
| `--error` | `#DC2626` | |
| `--info` | `#0284C7` | |

Status colors appear as a 6px left rule or a 8px filled square, **not** as pill badges by default. Pills are reserved for workflow version numbers and risk levels.

Theme persistence: `localStorage` key `agentops.theme` = `dark | light | system`. Default `dark`.

## 3. Typography

- **UI:** Geist, fallback Inter, then system UI. Weights 400/500/600. Do not use 700+ in the product UI.
- **Identifiers, JSON, node IDs, execution IDs, metrics, code:** Geist Mono, 12/13px.
- Scale (4px-aligned line-heights):

| Token | Size / line-height / weight | Use |
|---|---|---|
| `display` | 20 / 28 / 500 | Page titles in the toolbar, never oversized dashboard headings |
| `title` | 16 / 24 / 500 | Panel headers, modal titles |
| `body` | 13 / 20 / 400 | Default |
| `body-medium` | 13 / 20 / 500 | Table primary cells, nav items |
| `caption` | 12 / 16 / 400 | Secondary table cells, timestamps |
| `micro` | 11 / 14 / 500 | Node type labels, status ticks |

Tracking: `-0.01em` on `display`/`title`; `0` elsewhere. Numeric metrics use `font-variant-numeric: tabular-nums`.

## 4. Spacing, radius, elevation

- **4px grid.** Padding, gaps, insets: 4, 8, 12, 16, 20, 24, 32. No 6/10/14 except icon optical alignment.
- **Radius:** 4px controls/inputs; 6px nodes, menus, dialogs; **never** 16px+ "card blobs". The app shell itself is square (no outer rounding).
- **Elevation:** prefer 1px `border` over shadow. Light theme may add `0 1px 2px rgba(17,20,24,0.06)` on `--bg-elevated`. Dark theme: no drop shadows except the command palette (`0 8px 24px rgba(0,0,0,0.45)`).
- **Borders:** 1px solid `--border`. Selected: `--border-strong` or 1px `--accent`.
- **Motion:** 120–200ms `ease-out` on color, opacity, transform of interactive chrome. `prefers-reduced-motion: reduce` → duration 0. Never delay a save/publish/run behind animation.

## 5. Anti-slop rules (non-negotiable)

Never use:

- Purple-blue gradient backgrounds
- Glassmorphism, neon glow, decorative blobs, floating orbs
- Emojis as interface icons (Lucide only)
- Fake testimonials, logos, metrics, or decorative charts
- Generic marketing copy or three-column feature cards inside the app
- Oversized dashboard headings / generic heroes on authenticated pages
- Excessive badges and pill-shaped containers
- Gratuitous sparkle / magic-wand icons
- Making every section a card

Prefer tables, split panes, toolbars, inspectors, timelines, tabs, and structured layouts. Every element must have a functional purpose.

## 6. Component inventory

Built on Radix / shadcn primitives, restyled to these tokens. Do not ship unused shadcn demos.

| Component | Notes |
|---|---|
| Button | `primary` (accent fill), `secondary` (border), `ghost`, `danger`. Height 28px compact / 32px default. No 44px marketing buttons. |
| Input / Textarea / Select | 32px height, 4px radius, muted placeholder. |
| Table | Sticky header, 36px rows, hover `--bg-hover`, no zebra. Empty state is a single caption row, not an illustration. |
| Tabs | Underline, not pills. |
| Split pane | Drag handle 4px, persisted sizes in Zustand. |
| Inspector | Right pane; stacked labeled fields; JSON viewer (monospace, collapsible). |
| Timeline | Vertical 1px rule, 8px status dots, timestamp in caption. |
| Dialog | 6px radius, 1px border, no overlay blur. Confirm destructive actions here. |
| Command palette | Cmd/Ctrl+K. Groups: Go to, Actions, Recent executions. Keyboard-first. |
| Toast | Bottom-right, 4s, one at a time; errors persist until dismissed. |
| Skeleton | 4px-radius bars matching layout; no shimmer gradient. |
| Tooltip | 200ms delay, caption type. |
| StatusTick | 8px square in status color + caption label. |

Icons: Lucide, 16px default, 14px in tables/nodes, stroke 1.5. One icon language throughout.

## 7. Application shell

Desktop-first. Compact.

```
+--+---------------------------+
|N | breadcrumbs     actions  U|
|A |---------------------------|
|V |                           |
|  |         page body         |
|  |                           |
+--+---------------------------+
```

- **Left nav (220px / collapsed 48px):** brand, workspace switcher, then Overview, Workflows, Executions, Approvals (badge = pending count), Knowledge, Tools, Evaluations, Observability, Settings. Bottom: Model keys (admins), theme toggle.
- **Top bar 40px:** breadcrumbs, global search (opens palette), contextual page actions, notifications bell, user avatar.
- Global search and command palette share the same Cmd/Ctrl+K surface.
- Authenticated pages **do not** have marketing heroes. Overview is an operational control center.

## 8. Overview dashboard

Operational, not promotional. All figures from `/metrics/overview`. Empty state copy is specific ("No executions in this workspace yet. Publish a workflow and run it.") — never fake numbers.

Layout (12-col grid, 16px gap):

1. **KPI strip** (full width, not cards-as-tiles): five metric cells in one bordered row — success rate, active executions, pending approvals, avg latency, estimated spend. Caption + tabular number.
2. **Execution trend** (8 col) — Recharts line of runs/day, real data, axes labeled.
3. **Failure breakdown** (4 col) — table of error codes × count, not a donut for its own sake.
4. **Recent runs** (8 col) — table: id, workflow, status tick, duration, cost, started.
5. **Alerts** (4 col) — list of operational alerts (approvals expiring, ingestion failures, budget trips). Empty: "No alerts."

## 9. Workflow editor (flagship visual)

Three-pane layout:

| Pane | Width | Contents |
|---|---|---|
| Left — node library | 220px, collapsible | Searchable list grouped by type. Drag onto canvas or click-to-add. |
| Center — canvas | flex | React Flow. Dot grid at 16px. Minimap bottom-left. Controls bottom-right. |
| Right — inspector | 320px | Selected node properties; empty selection shows workflow-level config (model, budgets). |

**Toolbar (40px):** name (inline edit), version chip (`draft` / `vN`), validation status, Save, Publish, Run. Keyboard: `⌘S` save, `⌘Enter` run, `Del` delete selected, `⌘Z`/`⇧⌘Z` undo/redo.

**Nodes:** 180×64 default, 6px radius, 1px `--border`, 12px type label (micro, muted) + 13px name. Distinct identities via a 3px left color rule (not loud fills):

| Type | Rule color |
|---|---|
| trigger | `--info` |
| llm_agent | `--accent` |
| knowledge_retrieval | `--success` |
| tool_call | `--warning` |
| condition | `--text-secondary` |
| transform | `--text-muted` |
| approval | `--error` (as "gate", not as failure) |
| output | `--text-primary` |

Handles: 8px, `--border-strong`, left target / right source. Labels on edges only for condition branches (`true`/`false`/`escalate`).

**Live run overlay:** executing node gets `--accent` border + `--accent-subtle` fill; succeeded a success tick; failed an error tick; awaiting-approval a warning pulse (opacity only, 160ms, disabled under reduced-motion).

Validation issues list under the toolbar as a compact table (severity, node, message) — not toast spam.

## 10. Execution detail

Debugging interface, not a report.

- **Header:** execution ID (mono), workflow + version, status tick, started/completed, duration, tokens, cost, Cancel (if cancellable).
- **Body split:** left 40% chronological event timeline; center 35% execution graph (same node visual language, read-only, current node highlighted); right 25% selected-step inspector (sanitized JSON in / out, error, retries, citations, token/latency).
- JSON viewer: collapsible, copy button, redaction markers (`[redacted]`) rendered as muted chips — never raw secrets.
- Source citations: filename, chunk index, excerpt, link to Knowledge document.
- Errors: code + message + node; retry attempts listed, not hidden.

## 11. Approval inbox

Table-first: requested action, workflow, execution, risk, requested at, expires. Row click opens a **split detail**: left evidence (transaction summary, policy citations), right exact tool arguments (frozen JSON) + expected side effects + Approve / Reject. Reject requires a reason field. Payload is read-only; there is no "edit then approve".

## 12. Interaction quality

- Loading: skeletons matching the destination layout.
- Empty states: one sentence + one primary action. No illustrations.
- Error boundaries: page-level recovery with `request_id`.
- Inline validation on inspector fields; publish blocked until graph validates.
- Focus: 2px `--accent` ring, 2px offset. Keyboard nav for tables, palette, canvas (React Flow defaults + documented shortcuts).
- Contrast: WCAG AA for text; status color never the sole channel (tick + label).
- Responsive: shell collapses nav below 1024px; editor stacks panes below 1280px (library overlay, inspector overlay). Phone is usable for Approvals/Executions lists, not a design target for the canvas.
- Confirmation dialogs for publish, archive, cancel execution, reject last owner change, delete knowledge document.

## 13. QA checklist (Phase 7)

Inspect actual rendered pages at 1440, 1024, 768, 390 widths. Fix overflow, spacing drift, alignment, weak contrast, clutter, broken stacking, type inconsistency, unclear hover/focus/disabled/loading states. Compiling is not done.
