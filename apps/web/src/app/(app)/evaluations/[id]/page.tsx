"use client";

import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { api, wsPath } from "@/lib/api";
import { shortId } from "@/lib/format";
import { useWorkspaceId } from "@/lib/useWorkspace";
import { EmptyState, JsonBlock, PageHeader, Panel, TextLink } from "@/components/ui";

export default function EvalRunPage() {
  const { id } = useParams<{ id: string }>();
  const ws = useWorkspaceId();
  const q = useQuery({
    queryKey: ["evalrun", ws, id],
    enabled: !!ws,
    queryFn: () =>
      api<{
        summary: unknown;
        results: { case: string; category: string; passed: boolean; execution_id: string | null; scores: unknown }[];
      }>(wsPath(ws!, `/evaluation-runs/${id}`)),
  });
  return (
    <div className="page">
      <PageHeader title="Evaluation results" description="Case-level pass/fail against deterministic assertions." />
      <Panel title="Summary" className="mb-4">
        <div className="p-3">
          <JsonBlock value={q.data?.summary ?? {}} />
        </div>
      </Panel>
      <Panel>
        {(q.data?.results || []).length === 0 ? (
          <EmptyState>{q.isLoading ? "Loading results…" : "No case results yet."}</EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Case</th>
                <th>Category</th>
                <th>Passed</th>
                <th>Trace</th>
              </tr>
            </thead>
            <tbody>
              {(q.data?.results || []).map((r) => (
                <tr key={r.case}>
                  <td className="mono text-[12px]">{r.case}</td>
                  <td>{r.category}</td>
                  <td className={r.passed ? "text-[var(--success)]" : "text-[var(--error)]"}>{r.passed ? "yes" : "no"}</td>
                  <td className="mono text-[12px]">
                    {r.execution_id ? <TextLink href={`/executions/${r.execution_id}`}>{shortId(r.execution_id)}</TextLink> : "—"}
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
