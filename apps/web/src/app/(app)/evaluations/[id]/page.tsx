"use client";

import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { api, wsPath } from "@/lib/api";
import { useWorkspaceId } from "@/lib/useWorkspace";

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
    <div className="p-4">
      <h1 className="mb-3 text-[20px] font-medium">Evaluation results</h1>
      <pre className="mb-4 font-mono text-[11px]">{JSON.stringify(q.data?.summary, null, 2)}</pre>
      <table className="w-full border text-left">
        <thead className="text-[12px] text-[var(--text-muted)]">
          <tr>
            <th className="px-3 py-2">Case</th>
            <th>Category</th>
            <th>Passed</th>
            <th>Trace</th>
          </tr>
        </thead>
        <tbody>
          {(q.data?.results || []).map((r) => (
            <tr key={r.case} className="border-t">
              <td className="px-3 py-2 font-mono text-[12px]">{r.case}</td>
              <td>{r.category}</td>
              <td>{r.passed ? "yes" : "no"}</td>
              <td className="font-mono text-[12px]">
                {r.execution_id ? <Link href={`/executions/${r.execution_id}`}>{r.execution_id.slice(0, 8)}</Link> : "—"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
