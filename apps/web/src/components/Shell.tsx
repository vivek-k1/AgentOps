"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  BookOpen,
  CheckSquare,
  FlaskConical,
  LayoutDashboard,
  Moon,
  PanelLeft,
  Search,
  Settings,
  Sun,
  Telescope,
  Workflow,
  Wrench,
} from "lucide-react";
import { api, wsPath } from "@/lib/api";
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

const LABELS: Record<string, string> = {
  overview: "Overview",
  workflows: "Workflows",
  executions: "Executions",
  approvals: "Approvals",
  knowledge: "Knowledge",
  tools: "Tools",
  evaluations: "Evaluations",
  observability: "Observability",
  settings: "Settings",
};

function crumbs(pathname: string) {
  const parts = pathname.split("/").filter(Boolean);
  return parts.map((part, index) => {
    const href = `/${parts.slice(0, index + 1).join("/")}`;
    const label = LABELS[part] || (part.length > 12 ? `${part.slice(0, 8)}…` : part);
    return { href, label };
  });
}

export function Shell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { me, setMe, workspaceId, setWorkspaceId } = useAppStore();
  const [palette, setPalette] = useState(false);
  const [query, setQuery] = useState("");
  const [collapsed, setCollapsed] = useState(false);
  const [pending, setPending] = useState(0);
  const [theme, setTheme] = useState<"dark" | "light">("dark");

  useEffect(() => {
    const stored = localStorage.getItem("agentops.theme") || "dark";
    const next = stored === "light" ? "light" : "dark";
    setTheme(next);
    document.documentElement.setAttribute("data-theme", next);
    api<{ csrf_token: string }>("/api/v1/auth/csrf").catch(() => undefined);
    api<{ id: string; email: string; display_name: string; workspaces: never[] }>("/api/v1/auth/me")
      .then(setMe)
      .catch(() => router.replace("/login"));
  }, [router, setMe]);

  useEffect(() => {
    if (!workspaceId) return;
    api<{ pending_approvals: number }>(wsPath(workspaceId, "/metrics/overview"))
      .then((data) => setPending(data.pending_approvals || 0))
      .catch(() => undefined);
  }, [workspaceId, pathname]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPalette((v) => !v);
      }
      if (e.key === "Escape") setPalette(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const trail = useMemo(() => crumbs(pathname), [pathname]);
  const filteredNav = NAV.filter((item) => item.label.toLowerCase().includes(query.toLowerCase()));

  if (!me) {
    return (
      <div className="flex h-screen items-center justify-center text-[var(--text-muted)]">
        Loading workspace…
      </div>
    );
  }

  const workspace = me.workspaces.find((w) => w.id === workspaceId);

  return (
    <div className="flex h-screen">
      <aside
        className="flex h-full shrink-0 flex-col overflow-hidden border-r bg-[var(--bg-surface)]"
        style={{ width: collapsed ? 52 : 228 }}
      >
        <div className="flex h-11 items-center gap-2 border-b px-3">
          <button type="button" onClick={() => setCollapsed((c) => !c)} aria-label="Collapse navigation">
            <Mark size={16} />
          </button>
          {!collapsed && <span className="text-[13px] font-medium tracking-tight">AgentOps</span>}
          {!collapsed && (
            <button
              type="button"
              className="ml-auto text-[var(--text-muted)] hover:text-[var(--text-primary)]"
              onClick={() => setCollapsed(true)}
              aria-label="Collapse navigation"
            >
              <PanelLeft size={14} />
            </button>
          )}
        </div>
        {!collapsed && (
          <div className="px-2 pt-2">
            <select
              className="select h-8 text-[12px]"
              value={workspaceId ?? ""}
              onChange={(e) => setWorkspaceId(e.target.value)}
            >
              {me.workspaces.map((w) => (
                <option key={w.id} value={w.id}>
                  {w.name}
                </option>
              ))}
            </select>
          </div>
        )}
        <nav className="min-h-0 flex-1 overflow-y-auto p-2">
          {NAV.map((item) => {
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`shell-nav-item ${active ? "is-active" : ""}`}
                title={item.label}
              >
                <Icon size={16} strokeWidth={1.5} />
                {!collapsed && <span>{item.label}</span>}
                {!collapsed && item.href === "/approvals" && pending > 0 ? (
                  <span className="nav-badge">{pending}</span>
                ) : null}
              </Link>
            );
          })}
        </nav>
        {!collapsed && me.workspaces.some((w) => w.role === "admin" || w.role === "owner") && (
          <ProviderKeys variant="sidebar" />
        )}
        <div className="shrink-0 border-t p-2">
          <button
            className="shell-nav-item w-full"
            onClick={() => {
              const next = theme === "dark" ? "light" : "dark";
              setTheme(next);
              document.documentElement.setAttribute("data-theme", next);
              localStorage.setItem("agentops.theme", next);
            }}
          >
            {theme === "dark" ? <Sun size={16} strokeWidth={1.5} /> : <Moon size={16} strokeWidth={1.5} />}
            {!collapsed && <span>{theme === "dark" ? "Light theme" : "Dark theme"}</span>}
          </button>
        </div>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-11 items-center justify-between border-b bg-[var(--bg-surface)] px-4">
          <nav className="flex min-w-0 items-center gap-2 text-[12px] text-[var(--text-muted)]">
            <span className="truncate">{workspace?.name || "Workspace"}</span>
            {trail.map((crumb) => (
              <span key={crumb.href} className="flex items-center gap-2">
                <span>/</span>
                <Link href={crumb.href} className="truncate text-[var(--text-secondary)] hover:text-[var(--text-primary)]">
                  {crumb.label}
                </Link>
              </span>
            ))}
          </nav>
          <div className="flex items-center gap-3">
            <button className="btn btn-secondary btn-sm gap-2" onClick={() => setPalette(true)}>
              <Search size={14} strokeWidth={1.5} />
              <span className="text-[var(--text-muted)]">Search</span>
              <kbd className="mono text-[10px] text-[var(--text-muted)]">Ctrl K</kbd>
            </button>
            <div className="flex items-center gap-2">
              <span className="flex h-6 w-6 items-center justify-center border bg-[var(--bg-app)] text-[11px] font-medium">
                {(me.display_name || me.email).slice(0, 1).toUpperCase()}
              </span>
              <span className="hidden text-[12px] text-[var(--text-secondary)] lg:inline">{me.display_name || me.email}</span>
            </div>
          </div>
        </header>
        <main className="min-h-0 flex-1 overflow-auto">{children}</main>
      </div>
      {palette && (
        <div className="fixed inset-0 z-50 bg-black/50" onClick={() => setPalette(false)}>
          <div
            className="mx-auto mt-24 w-[min(520px,calc(100%-32px))] border bg-[var(--bg-elevated)] p-2"
            style={{ boxShadow: "var(--shadow-overlay)" }}
            onClick={(e) => e.stopPropagation()}
          >
            <input
              autoFocus
              className="input mb-2"
              placeholder="Go to…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
            {filteredNav.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className="shell-nav-item"
                onClick={() => {
                  setPalette(false);
                  setQuery("");
                }}
              >
                <item.icon size={16} strokeWidth={1.5} />
                {item.label}
              </Link>
            ))}
            {filteredNav.length === 0 && <p className="px-2 py-3 text-[12px] text-[var(--text-muted)]">No matches.</p>}
          </div>
        </div>
      )}
    </div>
  );
}
