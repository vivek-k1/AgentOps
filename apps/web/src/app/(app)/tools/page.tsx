"use client";

import { useQuery } from "@tanstack/react-query";
import { api, wsPath } from "@/lib/api";
import { useWorkspaceId } from "@/lib/useWorkspace";
import { EmptyState, PageHeader, Panel } from "@/components/ui";

export default function ToolsPage() {
  const ws = useWorkspaceId();
  const q = useQuery({
    queryKey: ["tools", ws],
    enabled: !!ws,
    queryFn: () =>
      api<{
        items: { name: string; description: string; side_effect: string; requires_approval: boolean }[];
        mcp: { name: string }[];
        providers: { id: string; label: string; configured: boolean }[];
      }>(wsPath(ws!, "/tools")),
  });
  return (
    <div className="page">
      <PageHeader title="Tools" description="Typed tools, MCP resources, and model providers available to this workspace." />
      <Panel title="Registry" className="mb-4">
        {(q.data?.items || []).length === 0 ? (
          <EmptyState>{q.isLoading ? "Loading tools…" : "No tools registered."}</EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Side effect</th>
                <th>Approval</th>
                <th>Description</th>
              </tr>
            </thead>
            <tbody>
              {(q.data?.items || []).map((t) => (
                <tr key={t.name}>
                  <td className="mono text-[12px]">{t.name}</td>
                  <td>{t.side_effect}</td>
                  <td>{t.requires_approval ? "required" : "—"}</td>
                  <td className="text-[12px] text-[var(--text-secondary)]">{t.description}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>
      <div className="grid gap-4 lg:grid-cols-2">
        <Panel title="MCP resources">
          {(q.data?.mcp || []).length === 0 ? (
            <EmptyState>No MCP resources allowlisted.</EmptyState>
          ) : (
            <ul className="space-y-1 p-3 font-mono text-[12px]">
              {(q.data?.mcp || []).map((m) => (
                <li key={m.name}>{m.name}</li>
              ))}
            </ul>
          )}
        </Panel>
        <Panel title="Model providers">
          <ul className="p-3 text-[12px]">
            {(q.data?.providers || []).map((p) => (
              <li key={p.id} className="flex items-center justify-between py-1">
                <span>{p.label}</span>
                <span className={p.configured ? "text-[var(--success)]" : "text-[var(--text-muted)]"}>
                  {p.configured ? "configured" : "not configured"}
                </span>
              </li>
            ))}
          </ul>
        </Panel>
      </div>
    </div>
  );
}
