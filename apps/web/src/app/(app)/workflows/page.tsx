"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { api, wsPath } from "@/lib/api";
import { useWorkspaceId } from "@/lib/useWorkspace";

export default function WorkflowsPage() {
  const ws = useWorkspaceId();
  const qc = useQueryClient();
  const q = useQuery({
    queryKey: ["workflows", ws],
    enabled: !!ws,
    queryFn: () => api<{ items: { id: string; name: string }[] }>(wsPath(ws!, "/workflows")),
  });
  const create = useMutation({
    mutationFn: () =>
      api<{ id: string }>(wsPath(ws!, "/workflows"), {
        method: "POST",
        body: JSON.stringify({ name: "Untitled workflow", description: "" }),
      }),
    onSuccess: (d) => {
      qc.invalidateQueries({ queryKey: ["workflows", ws] });
      window.location.href = `/workflows/${d.id}`;
    },
  });
  return (
    <div className="p-4">
      <div className="mb-3 flex items-center justify-between">
        <h1 className="text-[20px] font-medium">Workflows</h1>
        <button className="h-8 rounded-[4px] bg-[var(--accent)] px-3 text-white" onClick={() => create.mutate()}>
          New workflow
        </button>
      </div>
      <table className="w-full border text-left">
        <thead className="bg-[var(--bg-surface)] text-[12px] text-[var(--text-muted)]">
          <tr>
            <th className="px-3 py-2">Name</th>
            <th className="px-3 py-2">ID</th>
          </tr>
        </thead>
        <tbody>
          {(q.data?.items || []).map((w) => (
            <tr key={w.id} className="border-t hover:bg-[var(--bg-hover)]">
              <td className="px-3 py-2">
                <Link href={`/workflows/${w.id}`}>{w.name}</Link>
              </td>
              <td className="px-3 py-2 font-mono text-[12px] text-[var(--text-muted)]">{w.id}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
