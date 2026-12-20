"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api, wsPath } from "@/lib/api";
import { shortId } from "@/lib/format";
import { useWorkspaceId } from "@/lib/useWorkspace";
import { StatusTick } from "@/components/StatusTick";
import { EmptyState, PageHeader, Panel, TextLink } from "@/components/ui";

export default function EvaluationsPage() {
  const ws = useWorkspaceId();
  const qc = useQueryClient();
  const ds = useQuery({
    queryKey: ["datasets", ws],
    enabled: !!ws,
    queryFn: () => api<{ items: { id: string; name: string }[] }>(wsPath(ws!, "/evaluation-datasets")),
  });
  const wfs = useQuery({
    queryKey: ["workflows", ws],
    enabled: !!ws,
    queryFn: () => api<{ items: { id: string; name: string }[] }>(wsPath(ws!, "/workflows")),
  });
  const runs = useQuery({
    queryKey: ["evalruns", ws],
    enabled: !!ws,
    refetchInterval: 2000,
    queryFn: () =>
      api<{ items: { id: string; status: string; summary: { pass_rate?: number; total?: number; passed?: number } }[] }>(
        wsPath(ws!, "/evaluation-runs"),
      ),
  });
  const start = useMutation({
    mutationFn: async () => {
      const dataset = ds.data?.items[0];
      const wf = wfs.data?.items[0];
      if (!dataset || !wf || !ws) throw new Error("Need dataset and workflow");
      const full = await api<{ versions: { id: string }[] }>(wsPath(ws, `/workflows/${wf.id}`));
      const vid = full.versions[0]?.id;
      if (!vid) throw new Error("Publish a workflow version first");
      return api(wsPath(ws, "/evaluation-runs"), {
        method: "POST",
        body: JSON.stringify({ dataset_id: dataset.id, workflow_version_id: vid }),
      });
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["evalruns", ws] }),
  });
  const items = runs.data?.items || [];
  return (
    <div className="page">
      <PageHeader
        title="Evaluations"
        description={`${(ds.data?.items || [])[0]?.name || "No dataset"} — deterministic assertions; LLM-as-judge is not ground truth.`}
        actions={
          <button className="btn btn-primary" disabled={start.isPending} onClick={() => start.mutate()}>
            Run dataset
          </button>
        }
      />
      {start.error && <p className="mb-3 text-[12px] text-[var(--error)]">{(start.error as Error).message}</p>}
      <Panel>
        {items.length === 0 ? (
          <EmptyState>{runs.isLoading ? "Loading evaluation runs…" : "No evaluation runs yet."}</EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Run</th>
                <th>Status</th>
                <th>Pass rate</th>
              </tr>
            </thead>
            <tbody>
              {items.map((r) => (
                <tr key={r.id}>
                  <td className="mono text-[12px]">
                    <TextLink href={`/evaluations/${r.id}`}>{shortId(r.id, 12)}</TextLink>
                  </td>
                  <td>
                    <StatusTick status={r.status} />
                  </td>
                  <td className="mono">
                    {r.summary?.passed}/{r.summary?.total} (
                    {r.summary?.pass_rate != null ? Math.round(r.summary.pass_rate * 100) : "—"}%)
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>
    </div>
  );
}
