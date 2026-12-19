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

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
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
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center">
      <form onSubmit={onSubmit} className="w-[360px] border bg-[var(--bg-surface)] p-6">
        <Link href="/" className="mb-4 flex items-center gap-2">
          <Mark />
          <div>
            <div className="text-[16px] font-medium">AgentOps</div>
            <div className="text-[12px] text-[var(--text-muted)]">Operational AI workflows</div>
          </div>
        </Link>
        <label className="mb-2 block text-[12px] text-[var(--text-secondary)]">Email</label>
        <input
          className="mb-3 h-8 w-full rounded-[4px] border bg-transparent px-2"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <label className="mb-2 block text-[12px] text-[var(--text-secondary)]">Password</label>
        <input
          type="password"
          className="mb-4 h-8 w-full rounded-[4px] border bg-transparent px-2"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        {error && <p className="mb-3 text-[12px] text-[var(--error)]">{error}</p>}
        <button className="h-8 w-full rounded-[4px] bg-[var(--accent)] text-[13px] text-white">
          {mode === "login" ? "Sign in" : "Create account"}
        </button>
        <button
          type="button"
          className="mt-3 w-full text-[12px] text-[var(--text-muted)]"
          onClick={() => setMode(mode === "login" ? "register" : "login")}
        >
          {mode === "login" ? "Need an account?" : "Have an account?"}
        </button>
      </form>
    </div>
  );
}
