"use client";

import { useQuery } from "@tanstack/react-query";
import { api, wsPath } from "@/lib/api";
import { useWorkspaceId } from "@/lib/useWorkspace";

export default function ObservabilityPage() {
  const ws = useWorkspaceId();
  const q = useQuery({
    queryKey: ["audit", ws],
    enabled: !!ws,
    queryFn: () =>
      api<{ items: { id: number; action: string; resource_type: string; created_at: string }[] }>(
        wsPath(ws!, "/audit-events"),
      ),
  });
  return (
    <div className="p-4">
      <h1 className="mb-3 text-[20px] font-medium">Observability</h1>
      <p className="mb-3 text-[12px] text-[var(--text-muted)]">
        Audit log. Langfuse/OTel export is optional and only active when env keys are set.
      </p>
      <table className="w-full border text-left">
        <thead className="text-[12px] text-[var(--text-muted)]">
          <tr>
            <th className="px-3 py-2">When</th>
            <th>Action</th>
            <th>Resource</th>
          </tr>
        </thead>
        <tbody>
          {(q.data?.items || []).map((e) => (
            <tr key={e.id} className="border-t">
              <td className="px-3 py-2 font-mono text-[12px]">{e.created_at}</td>
              <td>{e.action}</td>
              <td>{e.resource_type}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
