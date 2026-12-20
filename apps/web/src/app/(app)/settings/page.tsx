"use client";

import { api } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { useRouter } from "next/navigation";
import { ProviderKeys } from "@/components/ProviderKeys";
import { PageHeader, Panel } from "@/components/ui";

export default function SettingsPage() {
  const me = useAppStore((s) => s.me);
  const router = useRouter();
  const canManageKeys = me?.workspaces.some((w) => w.role === "admin" || w.role === "owner");
  return (
    <div className="page">
      <PageHeader title="Settings" description="Account, workspace membership, and server-side model credentials." />
      <Panel className="mb-4 max-w-2xl">
        <dl className="grid grid-cols-[140px_1fr] gap-x-4 gap-y-3 p-4 text-[13px]">
          <dt className="text-[var(--text-muted)]">User</dt>
          <dd>{me?.email}</dd>
          <dt className="text-[var(--text-muted)]">Workspaces</dt>
          <dd>{me?.workspaces.map((w) => `${w.name} (${w.role})`).join(", ")}</dd>
          <dt className="text-[var(--text-muted)]">Provider keys</dt>
          <dd>Encrypted on the server. Environment variables remain a fallback.</dd>
        </dl>
      </Panel>
      {canManageKeys && (
        <Panel className="mb-4 max-w-sm">
          <ProviderKeys variant="panel" />
        </Panel>
      )}
      <button
        className="btn btn-secondary"
        onClick={async () => {
          await api("/api/v1/auth/logout", { method: "POST" });
          router.push("/login");
        }}
      >
        Sign out
      </button>
    </div>
  );
}
