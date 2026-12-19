"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  Activity,
  BookOpen,
  CheckSquare,
  FlaskConical,
  LayoutDashboard,
  Search,
  Settings,
  Telescope,
  Workflow,
  Wrench,
} from "lucide-react";
import { api } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { Mark } from "./Mark";
import { ProviderKeys } from "./ProviderKeys";

const NAV = [
  { href: "/overview", label: "Overview", icon: LayoutDashboard },
  { href: "/workflows", label: "Workflows", icon: Workflow },
  { href: "/executions", label: "Executions", icon: Activity },
  { href: "/approvals", label: "Approvals", icon: CheckSquare },
  { href: "/knowledge", label: "Knowledge", icon: BookOpen },
  { href: "/tools", label: "Tools", icon: Wrench },
  { href: "/evaluations", label: "Evaluations", icon: FlaskConical },
  { href: "/observability", label: "Observability", icon: Telescope },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function Shell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { me, setMe, workspaceId, setWorkspaceId } = useAppStore();
  const [palette, setPalette] = useState(false);
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    const theme = localStorage.getItem("agentops.theme") || "dark";
    document.documentElement.setAttribute("data-theme", theme === "system" ? "dark" : theme);
    api<{ csrf_token: string }>("/api/v1/auth/csrf").catch(() => undefined);
    api<{ id: string; email: string; display_name: string; workspaces: never[] }>("/api/v1/auth/me")
      .then(setMe)
      .catch(() => router.replace("/login"));
  }, [router, setMe]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPalette((v) => !v);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  if (!me) {
    return <div className="p-8 text-[var(--text-muted)]">Loading…</div>;
  }

  return (
    <div className="flex h-screen">
      <aside
        className="flex h-full flex-col overflow-y-auto border-r bg-[var(--bg-surface)]"
        style={{ width: collapsed ? 48 : 220 }}
      >
        <div className="flex h-10 items-center gap-2 border-b px-3">
          <button type="button" onClick={() => setCollapsed((c) => !c)} aria-label="Collapse navigation">
            <Mark size={16} />
          </button>
          {!collapsed && <span className="text-[13px] font-medium tracking-tight">AgentOps</span>}
        </div>
        {!collapsed && (
          <select
            className="m-2 h-8 rounded-[4px] border bg-[var(--bg-app)] px-2 text-[12px]"
            value={workspaceId ?? ""}
            onChange={(e) => setWorkspaceId(e.target.value)}
          >
            {me.workspaces.map((w) => (
              <option key={w.id} value={w.id}>
                {w.name}
              </option>
            ))}
          </select>
        )}
        <nav className="flex-1 p-1">
          {NAV.map((item) => {
            const active = pathname.startsWith(item.href);
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className="mb-0.5 flex items-center gap-2 rounded-[4px] px-2 py-1.5"
                style={{
                  background: active ? "var(--accent-subtle)" : "transparent",
                  color: active ? "var(--accent)" : "var(--text-secondary)",
                }}
              >
                <Icon size={16} />
                {!collapsed && <span>{item.label}</span>}
              </Link>
            );
          })}
        </nav>
        {!collapsed && me.workspaces.some((w) => w.role === "admin" || w.role === "owner") && <ProviderKeys />}
        <div className="border-t p-2 text-[12px] text-[var(--text-muted)]">
          {!collapsed && (
            <button
              className="w-full text-left"
              onClick={() => {
                const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
                document.documentElement.setAttribute("data-theme", next);
                localStorage.setItem("agentops.theme", next);
              }}
            >
              Theme
            </button>
          )}
        </div>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-10 items-center justify-between border-b bg-[var(--bg-surface)] px-4">
          <div className="text-[12px] text-[var(--text-muted)]">{pathname}</div>
          <div className="flex items-center gap-3">
            <button
              className="flex items-center gap-2 rounded-[4px] border px-2 py-1 text-[12px] text-[var(--text-muted)]"
              onClick={() => setPalette(true)}
            >
              <Search size={14} /> Cmd/Ctrl K
            </button>
            <span className="text-[12px] text-[var(--text-secondary)]">{me.email}</span>
          </div>
        </header>
        <main className="min-h-0 flex-1 overflow-auto">{children}</main>
      </div>
      {palette && (
        <div className="fixed inset-0 z-50 bg-black/40" onClick={() => setPalette(false)}>
          <div
            className="mx-auto mt-24 w-[480px] rounded-[6px] border bg-[var(--bg-elevated)] p-2 shadow-lg"
            onClick={(e) => e.stopPropagation()}
          >
            {NAV.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className="block rounded-[4px] px-3 py-2 hover:bg-[var(--bg-hover)]"
                onClick={() => setPalette(false)}
              >
                {item.label}
              </Link>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
