"use client";

import { api } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { useRouter } from "next/navigation";

export default function SettingsPage() {
  const me = useAppStore((s) => s.me);
  const router = useRouter();
  return (
    <div className="p-4">
      <h1 className="mb-3 text-[20px] font-medium">Settings</h1>
      <dl className="mb-6 grid grid-cols-2 gap-2 text-[13px]">
        <dt className="text-[var(--text-muted)]">User</dt>
        <dd>{me?.email}</dd>
        <dt className="text-[var(--text-muted)]">Workspaces</dt>
        <dd>{me?.workspaces.map((w) => `${w.name} (${w.role})`).join(", ")}</dd>
        <dt className="text-[var(--text-muted)]">Provider keys</dt>
        <dd>Server environment only. Not editable in the UI.</dd>
      </dl>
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
