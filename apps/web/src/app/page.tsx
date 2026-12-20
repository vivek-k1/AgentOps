import Link from "next/link";
import { Mark } from "@/components/Mark";

const STEPS = [
  { n: "01", title: "Sign in", body: "Use the demo owner account. The workspace is [DEMO] Support Ops." },
  { n: "02", title: "Open the payment workflow", body: "Workflows lists [DEMO] Payment support. The canvas is the published flagship graph." },
  { n: "03", title: "Run a failed payment", body: "Run pauses on human approval before any refund tool is allowed to execute." },
  { n: "04", title: "Approve the SANDBOX refund", body: "Approvals shows the frozen payload. Approve or reject with a reason. No real money moves." },
  { n: "05", title: "Read the trace", body: "Executions shows the timeline, node steps, tokens, and the SANDBOX action result." },
];

export default function LandingPage() {
  return (
    <div className="landing min-h-screen bg-[var(--bg-app)] text-[var(--text-primary)]">
      <header className="sticky top-0 z-20 border-b bg-[var(--bg-surface)]/95 backdrop-blur-0">
        <div className="mx-auto flex h-12 max-w-[1120px] items-center justify-between px-6">
          <Link href="/" className="flex items-center gap-2">
            <Mark size={18} />
            <span className="text-[14px] font-medium tracking-tight">AgentOps</span>
          </Link>
          <nav className="flex items-center gap-4 text-[13px] text-[var(--text-secondary)]">
            <a href="#path" className="hidden sm:inline hover:text-[var(--text-primary)]">
              Flagship path
            </a>
            <a href="#guide" className="hidden sm:inline hover:text-[var(--text-primary)]">
              Guide
            </a>
            <a href="#control" className="hidden md:inline hover:text-[var(--text-primary)]">
              Control
            </a>
            <Link href="/login" className="btn btn-primary">
              Sign in
            </Link>
          </nav>
        </div>
      </header>

      <main>
        <section className="mx-auto grid max-w-[1120px] gap-10 px-6 py-16 lg:grid-cols-[1.1fr_0.9fr] lg:items-end">
          <div className="landing-rise">
            <p className="mb-3 font-mono text-[12px] text-[var(--text-muted)]">Operational AI workflows</p>
            <h1 className="max-w-[16ch] text-[40px] font-medium leading-[1.1] tracking-[-0.03em]">
              Design, run, and audit AI work without losing the trail.
            </h1>
            <p className="mt-5 max-w-[52ch] text-[15px] leading-6 text-[var(--text-secondary)]">
              AgentOps is a control plane for business workflows that mix deterministic steps, retrieval, model
              calls, typed tools, and human approval. The flagship path is failed-payment support ending in a
              SANDBOX refund.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/login" className="btn btn-primary h-9 px-4">
                Open the demo
              </Link>
              <a href="#guide" className="btn btn-secondary h-9 px-4">
                Follow the path
              </a>
            </div>
          </div>
          <ol className="landing-path border bg-[var(--bg-surface)]">
            {[
              ["Trigger", "Validate ticket payload"],
              ["Classify", "Intent, category, priority"],
              ["Retrieve", "Policy excerpts with citations"],
              ["Lookup", "SANDBOX transaction record"],
              ["Approve", "Payload-bound human gate"],
              ["Refund", "SANDBOX only, idempotent"],
            ].map(([name, detail], i) => (
              <li key={name} className="landing-step flex items-baseline gap-4 border-b px-4 py-3 last:border-b-0">
                <span className="w-6 font-mono text-[11px] text-[var(--text-muted)]">{String(i + 1).padStart(2, "0")}</span>
                <span className="w-20 text-[13px] font-medium">{name}</span>
                <span className="text-[12px] text-[var(--text-secondary)]">{detail}</span>
              </li>
            ))}
          </ol>
        </section>

        <section id="path" className="border-y bg-[var(--bg-surface)]">
          <div className="mx-auto max-w-[1120px] px-6 py-14">
            <h2 className="text-[20px] font-medium tracking-[-0.02em]">What the product actually does</h2>
            <p className="mt-2 max-w-[68ch] text-[13px] leading-5 text-[var(--text-secondary)]">
              This is not a chat window. Operators publish immutable workflow versions, run them, inspect every
              node, and keep sensitive tools behind approval. Keys for GPT, Claude, and OpenRouter stay on the
              server.
            </p>
            <div className="mt-8 grid gap-px bg-[var(--border)] md:grid-cols-3">
              {[
                ["Reliable", "Postgres checkpoints, unique step attempts, and idempotent tool keys. A worker restart resumes from the last saved node."],
                ["Observable", "Each execution stores a chronological event log, token counts, and sanitized step output. Chain-of-thought is not shown."],
                ["Controllable", "Refunds require an approval bound to the exact payload hash and workflow version. Reject skips the sensitive tool."],
              ].map(([title, body]) => (
                <article key={title} className="bg-[var(--bg-surface)] p-5">
                  <h3 className="text-[14px] font-medium">{title}</h3>
                  <p className="mt-2 text-[13px] leading-5 text-[var(--text-secondary)]">{body}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        <section id="guide" className="mx-auto max-w-[1120px] px-6 py-14">
          <h2 className="text-[20px] font-medium tracking-[-0.02em]">Demo guide</h2>
          <p className="mt-2 text-[13px] text-[var(--text-secondary)]">
            Login: <span className="font-mono">owner@demo.agentops.local</span> /{" "}
            <span className="font-mono">demo-password-ok</span>
          </p>
          <div className="mt-8 grid gap-8 lg:grid-cols-[280px_1fr]">
            <ol className="space-y-5">
              {STEPS.map((step) => (
                <li key={step.n} className="landing-rise">
                  <div className="font-mono text-[11px] text-[var(--accent)]">{step.n}</div>
                  <div className="mt-1 text-[14px] font-medium">{step.title}</div>
                  <p className="mt-1 text-[13px] leading-5 text-[var(--text-secondary)]">{step.body}</p>
                </li>
              ))}
            </ol>
            <div className="space-y-4">
              <figure className="landing-frame border bg-[var(--bg-surface)]">
                <img src="/guide/workflow.svg?v=2" alt="AgentOps workflow editor showing the payment support graph" className="w-full" />
                <figcaption className="border-t px-3 py-2 text-[12px] text-[var(--text-muted)]">
                  Workflow editor — flagship payment graph
                </figcaption>
              </figure>
              <div className="grid gap-4 md:grid-cols-2">
                <figure className="landing-frame border bg-[var(--bg-surface)]">
                  <img src="/guide/approvals.svg?v=2" alt="Approval inbox for a SANDBOX refund" className="w-full" />
                  <figcaption className="border-t px-3 py-2 text-[12px] text-[var(--text-muted)]">
                    Approvals — frozen SANDBOX payload
                  </figcaption>
                </figure>
                <figure className="landing-frame border bg-[var(--bg-surface)]">
                  <img src="/guide/execution.svg?v=2" alt="Execution timeline and SANDBOX refund output" className="w-full" />
                  <figcaption className="border-t px-3 py-2 text-[12px] text-[var(--text-muted)]">
                    Execution — timeline, steps, result
                  </figcaption>
                </figure>
              </div>
            </div>
          </div>
        </section>

        <section id="control" className="border-t bg-[var(--bg-surface)]">
          <div className="mx-auto grid max-w-[1120px] gap-10 px-6 py-14 lg:grid-cols-2">
            <div>
              <h2 className="text-[20px] font-medium tracking-[-0.02em]">Models and secrets</h2>
              <p className="mt-3 text-[13px] leading-5 text-[var(--text-secondary)]">
                Local runs use the deterministic test provider until a live key is present. After sign-in, workspace
                admins can add GPT, Claude, or OpenRouter keys in the lower-left Model keys panel. The API encrypts
                them, returns only a short hint, and never writes the secret into the browser.
              </p>
            </div>
            <div>
              <h2 className="text-[20px] font-medium tracking-[-0.02em]">SANDBOX boundary</h2>
              <p className="mt-3 text-[13px] leading-5 text-[var(--text-secondary)]">
                Customers, tickets, and payment attempts in the demo are synthetic. The refund tool updates
                sandbox rows only. Evaluation cases cover injection, missing transactions, already-refunded
                payments, and approval requirements.
              </p>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t">
        <div className="mx-auto flex max-w-[1120px] items-center justify-between px-6 py-5 text-[12px] text-[var(--text-muted)]">
          <span>AgentOps</span>
          <Link href="/login" className="hover:text-[var(--text-primary)]">
            Sign in to the console
          </Link>
        </div>
      </footer>
    </div>
  );
}
