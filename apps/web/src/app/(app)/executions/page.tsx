"use client";

import { useQuery } from "@tanstack/react-query";
import { api, wsPath } from "@/lib/api";
import { formatWhen, shortId } from "@/lib/format";
import { useWorkspaceId } from "@/lib/useWorkspace";
import { StatusTick } from "@/components/StatusTick";
import { EmptyState, PageHeader, Panel, TextLink } from "@/components/ui";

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
  const items = q.data?.items || [];
  return (
    <div className="page">
      <PageHeader title="Executions" description="Every run keeps a timeline, step outputs, and token counts." />
      <Panel>
        {items.length === 0 ? (
          <EmptyState>{q.isLoading ? "Loading executions…" : "No executions yet."}</EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Status</th>
                <th>Node</th>
                <th>Created</th>
              </tr>
            </thead>
            <tbody>
              {items.map((e) => (
                <tr key={e.id}>
                  <td className="mono text-[12px]">
                    <TextLink href={`/executions/${e.id}`}>{shortId(e.id, 12)}</TextLink>
                  </td>
                  <td>
                    <StatusTick status={e.status} />
                  </td>
                  <td className="mono text-[12px]">{e.current_node_id || "—"}</td>
                  <td className="text-[12px] text-[var(--text-muted)]">{formatWhen(e.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>
    </div>
  );
}
