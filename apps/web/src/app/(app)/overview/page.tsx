"use client";

import { useQuery } from "@tanstack/react-query";
import { api, wsPath } from "@/lib/api";
import { formatWhen, shortId } from "@/lib/format";
import { useWorkspaceId } from "@/lib/useWorkspace";
import { StatusTick } from "@/components/StatusTick";
import { EmptyState, PageHeader, Panel, TextLink } from "@/components/ui";

type Overview = {
  success_rate: number | null;
  active_executions: number;
  pending_approvals: number;
  estimated_spend: number;
  total_executions: number;
  empty: boolean;
  failure_breakdown: { code: string; count: number }[];
  recent: { id: string; status: string; created_at: string }[];
};

export default function OverviewPage() {
  const ws = useWorkspaceId();
  const q = useQuery({
    queryKey: ["overview", ws],
    enabled: !!ws,
    queryFn: () => api<Overview>(wsPath(ws!, "/metrics/overview")),
  });
  const d = q.data;
  return (
    <div className="page">
      <PageHeader title="Overview" description="Live operational snapshot for this workspace." />
      {q.isLoading ? (
        <EmptyState>Loading metrics…</EmptyState>
      ) : !d || d.empty ? (
        <EmptyState>No executions in this workspace yet. Publish a workflow and run it.</EmptyState>
      ) : (
        <>
          <div className="kpi-strip mb-4">
            {[
              ["Success rate", d.success_rate == null ? "—" : `${Math.round(d.success_rate * 100)}%`],
              ["Active", String(d.active_executions)],
              ["Pending approvals", String(d.pending_approvals)],
              ["Executions", String(d.total_executions)],
              ["Est. spend", `$${d.estimated_spend.toFixed(4)}`],
            ].map(([k, v]) => (
              <div key={k} className="kpi-cell">
                <span>{k}</span>
                <strong>{v}</strong>
              </div>
            ))}
          </div>
          <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
            <Panel title="Recent runs" className="xl:col-span-8">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Execution</th>
                    <th>Status</th>
                    <th>Started</th>
                  </tr>
                </thead>
                <tbody>
                  {d.recent.map((r) => (
                    <tr key={r.id}>
                      <td className="mono text-[12px]">
                        <TextLink href={`/executions/${r.id}`}>{shortId(r.id)}</TextLink>
                      </td>
                      <td>
                        <StatusTick status={r.status} />
                      </td>
                      <td className="text-[12px] text-[var(--text-muted)]">{formatWhen(r.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Panel>
            <Panel title="Failure breakdown" className="xl:col-span-4">
              {d.failure_breakdown.length === 0 ? (
                <EmptyState>No failures.</EmptyState>
              ) : (
                <ul className="p-3 text-[12px]">
                  {d.failure_breakdown.map((f) => (
                    <li key={f.code} className="flex justify-between py-1">
                      <span className="mono">{f.code}</span>
                      <span className="mono">{f.count}</span>
                    </li>
                  ))}
                </ul>
              )}
            </Panel>
          </div>
        </>
      )}
    </div>
  );
}
