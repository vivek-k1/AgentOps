"use client";

import { useQuery } from "@tanstack/react-query";
import { api, wsPath } from "@/lib/api";
import { formatWhen } from "@/lib/format";
import { useWorkspaceId } from "@/lib/useWorkspace";
import { EmptyState, PageHeader, Panel } from "@/components/ui";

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
  const items = q.data?.items || [];
  return (
    <div className="page">
      <PageHeader
        title="Observability"
        description="Audit log. Langfuse/OTel export is optional and only active when env keys are set."
      />
      <Panel>
        {items.length === 0 ? (
          <EmptyState>{q.isLoading ? "Loading audit events…" : "No audit events yet."}</EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>When</th>
                <th>Action</th>
                <th>Resource</th>
              </tr>
            </thead>
            <tbody>
              {items.map((e) => (
                <tr key={e.id}>
                  <td className="mono text-[12px]">{formatWhen(e.created_at)}</td>
                  <td>{e.action}</td>
                  <td className="text-[var(--text-secondary)]">{e.resource_type}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>
    </div>
  );
}
