"use client";

import { api } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { useRouter } from "next/navigation";
import { ProviderKeys } from "@/components/ProviderKeys";

export default function SettingsPage() {
  const me = useAppStore((s) => s.me);
  const router = useRouter();
  const canManageKeys = me?.workspaces.some((w) => w.role === "admin" || w.role === "owner");
  return (
    <div className="p-4">
      <h1 className="mb-3 text-[20px] font-medium">Settings</h1>
      <dl className="mb-6 grid grid-cols-2 gap-2 text-[13px]">
        <dt className="text-[var(--text-muted)]">User</dt>
        <dd>{me?.email}</dd>
        <dt className="text-[var(--text-muted)]">Workspaces</dt>
        <dd>{me?.workspaces.map((w) => `${w.name} (${w.role})`).join(", ")}</dd>
        <dt className="text-[var(--text-muted)]">Provider keys</dt>
        <dd>Encrypted on the server. Environment variables remain a fallback.</dd>
      </dl>
      {canManageKeys && (
        <div className="mb-6 max-w-sm border bg-[var(--bg-surface)]">
          <ProviderKeys />
        </div>
      )}
      <button
        className="h-8 border px-3"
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
