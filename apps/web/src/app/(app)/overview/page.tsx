"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { api, wsPath } from "@/lib/api";
import { useWorkspaceId } from "@/lib/useWorkspace";
import { StatusTick } from "@/components/StatusTick";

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
    <div className="p-4">
      <h1 className="mb-4 text-[20px] font-medium leading-7">Overview</h1>
      {!d || d.empty ? (
        <p className="text-[var(--text-secondary)]">
          No executions in this workspace yet. Publish a workflow and run it.
        </p>
      ) : (
        <>
          <div className="mb-4 grid grid-cols-5 border">
            {[
              ["Success rate", d.success_rate == null ? "—" : `${Math.round(d.success_rate * 100)}%`],
              ["Active", String(d.active_executions)],
              ["Pending approvals", String(d.pending_approvals)],
              ["Executions", String(d.total_executions)],
              ["Est. spend", `$${d.estimated_spend.toFixed(4)}`],
            ].map(([k, v]) => (
              <div key={k} className="border-r px-3 py-3 last:border-r-0">
                <div className="text-[12px] text-[var(--text-muted)]">{k}</div>
                <div className="font-mono text-[16px] tabular-nums">{v}</div>
              </div>
            ))}
          </div>
          <div className="grid grid-cols-12 gap-4">
            <div className="col-span-8 border">
              <div className="border-b px-3 py-2 text-[12px] text-[var(--text-muted)]">Recent runs</div>
              <table className="w-full text-left">
                <tbody>
                  {d.recent.map((r) => (
                    <tr key={r.id} className="border-t">
                      <td className="px-3 py-2 font-mono text-[12px]">
                        <Link href={`/executions/${r.id}`}>{r.id.slice(0, 8)}</Link>
                      </td>
                      <td className="px-3 py-2">
                        <StatusTick status={r.status} />
                      </td>
                      <td className="px-3 py-2 text-[12px] text-[var(--text-muted)]">{r.created_at}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="col-span-4 border">
              <div className="border-b px-3 py-2 text-[12px] text-[var(--text-muted)]">Failure breakdown</div>
              {d.failure_breakdown.length === 0 ? (
                <p className="p-3 text-[12px] text-[var(--text-muted)]">No failures.</p>
              ) : (
                <ul className="p-3 text-[12px]">
                  {d.failure_breakdown.map((f) => (
                    <li key={f.code} className="flex justify-between">
                      <span className="font-mono">{f.code}</span>
                      <span>{f.count}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
