"use client";

import { useQuery } from "@tanstack/react-query";
import { api, wsPath } from "@/lib/api";
import { useWorkspaceId } from "@/lib/useWorkspace";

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
    <div className="p-4">
      <h1 className="mb-3 text-[20px] font-medium">Tools</h1>
      <table className="mb-6 w-full border text-left">
        <thead className="text-[12px] text-[var(--text-muted)]">
          <tr>
            <th className="px-3 py-2">Name</th>
            <th>Side effect</th>
            <th>Approval</th>
            <th>Description</th>
          </tr>
        </thead>
        <tbody>
          {(q.data?.items || []).map((t) => (
            <tr key={t.name} className="border-t">
              <td className="px-3 py-2 font-mono text-[12px]">{t.name}</td>
              <td>{t.side_effect}</td>
              <td>{t.requires_approval ? "required" : "—"}</td>
              <td className="text-[12px] text-[var(--text-secondary)]">{t.description}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <h2 className="mb-2 text-[16px] font-medium">MCP resources (allowlisted)</h2>
      <ul className="mb-6 font-mono text-[12px]">
        {(q.data?.mcp || []).map((m) => (
          <li key={m.name}>{m.name}</li>
        ))}
      </ul>
      <h2 className="mb-2 text-[16px] font-medium">Model providers</h2>
      <ul className="text-[12px]">
        {(q.data?.providers || []).map((p) => (
          <li key={p.id}>
            {p.label} — {p.configured ? "configured" : "not configured"}
          </li>
        ))}
      </ul>
    </div>
  );
}
