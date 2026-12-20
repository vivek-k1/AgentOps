"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Mark } from "@/components/Mark";
import { api } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("owner@demo.agentops.local");
  const [password, setPassword] = useState("demo-password-ok");
  const [error, setError] = useState<string | null>(null);
  const [mode, setMode] = useState<"login" | "register">("login");
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await api("/api/v1/auth/csrf");
      if (mode === "register") {
        await api("/api/v1/auth/register", {
          method: "POST",
          body: JSON.stringify({ email, password, display_name: email.split("@")[0] }),
        });
      } else {
        await api("/api/v1/auth/login", { method: "POST", body: JSON.stringify({ email, password }) });
      }
      router.push("/overview");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-shell">
      <aside className="auth-aside">
        <Link href="/" className="flex items-center gap-2">
          <Mark size={18} />
          <span className="text-[14px] font-medium tracking-tight">AgentOps</span>
        </Link>
        <div>
          <p className="mono mb-3 text-[12px] text-[var(--text-muted)]">Control plane</p>
          <h1 className="max-w-[14ch] text-[28px] font-medium leading-8 tracking-[-0.03em]">
            Sign in to inspect runs, approvals, and traces.
          </h1>
          <p className="mt-4 max-w-[42ch] text-[13px] leading-5 text-[var(--text-secondary)]">
            Demo workspace is preloaded. Refunds stay in SANDBOX. Keys stay on the server.
          </p>
        </div>
        <p className="mono text-[12px] text-[var(--text-muted)]">owner@demo.agentops.local</p>
      </aside>
      <div className="flex items-center justify-center p-6">
        <form onSubmit={onSubmit} className="auth-card">
          <Link href="/" className="mb-5 flex items-center gap-2 lg:hidden">
            <Mark />
            <div>
              <div className="text-[16px] font-medium">AgentOps</div>
              <div className="text-[12px] text-[var(--text-muted)]">Operational AI workflows</div>
            </div>
          </Link>
          <h2 className="mb-1 text-[16px] font-medium">{mode === "login" ? "Sign in" : "Create account"}</h2>
          <p className="mb-5 text-[12px] text-[var(--text-muted)]">
            {mode === "login" ? "Use the demo owner account or your workspace email." : "Register a local operator account."}
          </p>
          <label className="field mb-3">
            <span className="field-label">Email</span>
            <input className="input" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="username" />
          </label>
          <label className="field mb-4">
            <span className="field-label">Password</span>
            <input
              type="password"
              className="input"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
            />
          </label>
          {error && <p className="mb-3 text-[12px] text-[var(--error)]">{error}</p>}
          <button className="btn btn-primary w-full" disabled={busy}>
            {busy ? "Working…" : mode === "login" ? "Sign in" : "Create account"}
          </button>
          <button
            type="button"
            className="mt-3 w-full text-[12px] text-[var(--text-muted)] hover:text-[var(--text-primary)]"
            onClick={() => setMode(mode === "login" ? "register" : "login")}
          >
            {mode === "login" ? "Need an account?" : "Have an account?"}
          </button>
        </form>
      </div>
    </div>
  );
}
