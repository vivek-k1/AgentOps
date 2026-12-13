"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api, wsPath } from "@/lib/api";
import { useWorkspaceId } from "@/lib/useWorkspace";
import { StatusTick } from "@/components/StatusTick";

type Approval = {
  id: string;
  execution_id: string;
  tool_name: string;
  action_payload: unknown;
  evidence: unknown;
  expected_side_effects: string;
  status: string;
  risk_level: string;
  sandbox: boolean;
};

export default function ApprovalsPage() {
  const ws = useWorkspaceId();
  const qc = useQueryClient();
  const [sel, setSel] = useState<Approval | null>(null);
  const [reason, setReason] = useState("Approved after reviewing SANDBOX evidence");
  const q = useQuery({
    queryKey: ["approvals", ws],
    enabled: !!ws,
    refetchInterval: 2000,
    queryFn: () => api<{ items: Approval[] }>(wsPath(ws!, "/approvals?status=pending")),
  });
  const decide = useMutation({
    mutationFn: (decision: "approve" | "reject") =>
      api(wsPath(ws!, `/approvals/${sel!.id}/decision`), {
        method: "POST",
        body: JSON.stringify({ decision, reason }),
      }),
    onSuccess: () => {
      setSel(null);
      qc.invalidateQueries({ queryKey: ["approvals", ws] });
    },
  });
  return (
    <div className="flex h-full">
      <div className="w-1/2 overflow-auto border-r p-4">
        <h1 className="mb-3 text-[20px] font-medium">Approvals</h1>
        <table className="w-full text-left">
          <thead className="text-[12px] text-[var(--text-muted)]">
            <tr>
              <th className="py-2">Action</th>
              <th>Risk</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {(q.data?.items || []).map((a) => (
              <tr key={a.id} className="cursor-pointer border-t" onClick={() => setSel(a)}>
                <td className="py-2 font-mono text-[12px]">{a.tool_name}</td>
                <td>{a.risk_level}</td>
                <td>
                  <StatusTick status={a.status} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {(q.data?.items || []).length === 0 && (
          <p className="mt-4 text-[var(--text-muted)]">No pending approvals.</p>
        )}
      </div>
      <div className="w-1/2 overflow-auto p-4">
        {sel ? (
          <>
            <div className="mb-2 text-[12px] uppercase text-[var(--warning)]">SANDBOX</div>
            <div className="mb-2 font-mono">{sel.tool_name}</div>
            <p className="mb-2 text-[12px] text-[var(--text-secondary)]">{sel.expected_side_effects}</p>
            <pre className="mb-3 whitespace-pre-wrap border p-2 font-mono text-[11px]">
              {JSON.stringify(sel.action_payload, null, 2)}
            </pre>
            <pre className="mb-3 whitespace-pre-wrap border p-2 font-mono text-[11px]">
              {JSON.stringify(sel.evidence, null, 2)}
            </pre>
            <textarea
              className="mb-2 h-20 w-full border bg-transparent p-2"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
            />
            <div className="flex gap-2">
              <button className="h-8 bg-[var(--success)] px-3 text-black" onClick={() => decide.mutate("approve")}>
                Approve
              </button>
              <button className="h-8 border px-3" onClick={() => decide.mutate("reject")}>
                Reject
              </button>
            </div>
          </>
        ) : (
          <p className="text-[var(--text-muted)]">Select a request. Payloads are frozen; you cannot edit then approve.</p>
        )}
      </div>
    </div>
  );
}
