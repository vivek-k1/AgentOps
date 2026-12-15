"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api, wsPath } from "@/lib/api";
import { useWorkspaceId } from "@/lib/useWorkspace";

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
  return (
    <div className="p-4">
      <div className="mb-3 flex items-center justify-between">
        <h1 className="text-[20px] font-medium">Evaluations</h1>
        <button className="h-8 bg-[var(--accent)] px-3 text-white" onClick={() => start.mutate()}>
          Run dataset
        </button>
      </div>
      <p className="mb-4 text-[12px] text-[var(--text-secondary)]">
        {(ds.data?.items || [])[0]?.name || "No dataset"} — deterministic assertions; LLM-as-judge is not ground truth.
      </p>
      {start.error && <p className="mb-2 text-[var(--error)]">{(start.error as Error).message}</p>}
      <table className="w-full border text-left">
        <thead className="text-[12px] text-[var(--text-muted)]">
          <tr>
            <th className="px-3 py-2">Run</th>
            <th>Status</th>
            <th>Pass rate</th>
          </tr>
        </thead>
        <tbody>
          {(runs.data?.items || []).map((r) => (
            <tr key={r.id} className="border-t">
              <td className="px-3 py-2 font-mono text-[12px]">
                <a href={`/evaluations/${r.id}`}>{r.id}</a>
              </td>
              <td>{r.status}</td>
              <td className="font-mono">
                {r.summary?.passed}/{r.summary?.total} (
                {r.summary?.pass_rate != null ? Math.round(r.summary.pass_rate * 100) : "—"}%)
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
