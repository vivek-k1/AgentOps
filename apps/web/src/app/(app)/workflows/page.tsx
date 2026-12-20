"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api, wsPath } from "@/lib/api";
import { shortId } from "@/lib/format";
import { useWorkspaceId } from "@/lib/useWorkspace";
import { EmptyState, PageHeader, Panel, TextLink } from "@/components/ui";

export default function WorkflowsPage() {
  const ws = useWorkspaceId();
  const qc = useQueryClient();
  const q = useQuery({
    queryKey: ["workflows", ws],
    enabled: !!ws,
    queryFn: () => api<{ items: { id: string; name: string }[] }>(wsPath(ws!, "/workflows")),
  });
  const create = useMutation({
    mutationFn: () =>
      api<{ id: string }>(wsPath(ws!, "/workflows"), {
        method: "POST",
        body: JSON.stringify({ name: "Untitled workflow", description: "" }),
      }),
    onSuccess: (d) => {
      qc.invalidateQueries({ queryKey: ["workflows", ws] });
      window.location.href = `/workflows/${d.id}`;
    },
  });
  const items = q.data?.items || [];
  return (
    <div className="page">
      <PageHeader
        title="Workflows"
        description="Draft graphs, publish immutable versions, and run them from the editor."
        actions={
          <button className="btn btn-primary" onClick={() => create.mutate()} disabled={create.isPending}>
            New workflow
          </button>
        }
      />
      <Panel>
        {items.length === 0 ? (
          <EmptyState>{q.isLoading ? "Loading workflows…" : "No workflows yet. Create one to start."}</EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Name</th>
                <th>ID</th>
              </tr>
            </thead>
            <tbody>
              {items.map((w) => (
                <tr key={w.id}>
                  <td>
                    <TextLink href={`/workflows/${w.id}`}>{w.name}</TextLink>
                  </td>
                  <td className="mono text-[12px] text-[var(--text-muted)]">{shortId(w.id, 12)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>
    </div>
  );
}
