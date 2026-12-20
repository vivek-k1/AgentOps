"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api, wsPath } from "@/lib/api";
import { useWorkspaceId } from "@/lib/useWorkspace";
import { StatusTick } from "@/components/StatusTick";
import { EmptyState, JsonBlock, PageHeader } from "@/components/ui";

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
  const items = q.data?.items || [];
  return (
    <div className="flex h-full min-h-0 flex-col lg:flex-row">
      <div className="min-h-0 w-full overflow-auto border-b p-5 lg:w-1/2 lg:border-b-0 lg:border-r">
        <PageHeader title="Approvals" description="Sensitive tools pause here. Payloads are frozen." />
        {items.length === 0 ? (
          <EmptyState>No pending approvals.</EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Action</th>
                <th>Risk</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {items.map((a) => (
                <tr
                  key={a.id}
                  className={`cursor-pointer ${sel?.id === a.id ? "is-selected" : ""}`}
                  onClick={() => setSel(a)}
                >
                  <td className="mono text-[12px]">{a.tool_name}</td>
                  <td className="capitalize">{a.risk_level}</td>
                  <td>
                    <StatusTick status={a.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      <div className="min-h-0 w-full overflow-auto p-5 lg:w-1/2">
        {sel ? (
          <>
            <div className="mb-3 flex items-center justify-between gap-3">
              <div>
                <div className="mono text-[11px] uppercase tracking-wide text-[var(--warning)]">SANDBOX</div>
                <div className="mono mt-1 text-[13px]">{sel.tool_name}</div>
              </div>
              <StatusTick status={sel.status} />
            </div>
            <p className="mb-3 text-[12px] leading-5 text-[var(--text-secondary)]">{sel.expected_side_effects}</p>
            <div className="mb-2 text-[12px] text-[var(--text-muted)]">Frozen payload</div>
            <JsonBlock value={sel.action_payload} />
            <div className="mb-2 mt-3 text-[12px] text-[var(--text-muted)]">Evidence</div>
            <JsonBlock value={sel.evidence} />
            <label className="field mt-4">
              <span className="field-label">Reason</span>
              <textarea className="textarea" value={reason} onChange={(e) => setReason(e.target.value)} />
            </label>
            <div className="mt-3 flex gap-2">
              <button className="btn btn-success" disabled={decide.isPending} onClick={() => decide.mutate("approve")}>
                Approve
              </button>
              <button className="btn btn-secondary" disabled={decide.isPending} onClick={() => decide.mutate("reject")}>
                Reject
              </button>
            </div>
          </>
        ) : (
          <EmptyState>Select a request. Payloads are frozen; you cannot edit then approve.</EmptyState>
        )}
      </div>
    </div>
  );
}
