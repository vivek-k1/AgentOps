"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { api, wsPath } from "@/lib/api";
import { useWorkspaceId } from "@/lib/useWorkspace";
import { StatusTick } from "@/components/StatusTick";

export default function ExecutionsPage() {
  const ws = useWorkspaceId();
  const q = useQuery({
    queryKey: ["executions", ws],
    enabled: !!ws,
    refetchInterval: 3000,
    queryFn: () =>
      api<{ items: { id: string; status: string; created_at: string; current_node_id?: string }[] }>(
        wsPath(ws!, "/executions"),
      ),
  });
  return (
    <div className="p-4">
      <h1 className="mb-3 text-[20px] font-medium">Executions</h1>
      <table className="w-full border text-left">
        <thead className="text-[12px] text-[var(--text-muted)]">
          <tr>
            <th className="px-3 py-2">ID</th>
            <th className="px-3 py-2">Status</th>
            <th className="px-3 py-2">Node</th>
            <th className="px-3 py-2">Created</th>
          </tr>
        </thead>
        <tbody>
          {(q.data?.items || []).map((e) => (
            <tr key={e.id} className="border-t hover:bg-[var(--bg-hover)]">
              <td className="px-3 py-2 font-mono text-[12px]">
                <Link href={`/executions/${e.id}`}>{e.id}</Link>
              </td>
              <td className="px-3 py-2">
                <StatusTick status={e.status} />
              </td>
              <td className="px-3 py-2 font-mono text-[12px]">{e.current_node_id}</td>
              <td className="px-3 py-2 text-[12px] text-[var(--text-muted)]">{e.created_at}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
