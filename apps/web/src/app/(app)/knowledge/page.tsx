"use client";

import { useQuery } from "@tanstack/react-query";
import { api, wsPath } from "@/lib/api";
import { useWorkspaceId } from "@/lib/useWorkspace";
import { StatusTick } from "@/components/StatusTick";
import { EmptyState, PageHeader, Panel } from "@/components/ui";

export default function KnowledgePage() {
  const ws = useWorkspaceId();
  const kbs = useQuery({
    queryKey: ["kbs", ws],
    enabled: !!ws,
    queryFn: () => api<{ items: { id: string; name: string }[] }>(wsPath(ws!, "/knowledge-bases")),
  });
  const kb = kbs.data?.items[0];
  const docs = useQuery({
    queryKey: ["docs", ws, kb?.id],
    enabled: !!ws && !!kb,
    queryFn: () =>
      api<{ items: { id: string; filename: string; status: string; failure_reason: string; chunk_count: number }[] }>(
        wsPath(ws!, `/knowledge-bases/${kb!.id}/documents`),
      ),
  });
  async function upload(file: File) {
    if (!ws || !kb) return;
    const csrf = document.cookie.split("; ").find((c) => c.startsWith("csrf="))?.split("=")[1];
    const fd = new FormData();
    fd.append("file", file);
    await fetch(wsPath(ws, `/knowledge-bases/${kb.id}/documents`), {
      method: "POST",
      credentials: "include",
      headers: csrf ? { "X-CSRF-Token": decodeURIComponent(csrf) } : {},
      body: fd,
    });
    docs.refetch();
  }
  const items = docs.data?.items || [];
  return (
    <div className="page">
      <PageHeader
        title="Knowledge"
        description="Workspace-scoped documents. Retrieved text is treated as untrusted data."
        actions={
          kb ? (
            <label className="file-button">
              Upload document
              <input
                type="file"
                accept=".txt,.md,.pdf"
                onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])}
              />
            </label>
          ) : null
        }
      />
      <Panel>
        {items.length === 0 ? (
          <EmptyState>{docs.isLoading ? "Loading documents…" : "No documents in this knowledge base yet."}</EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>File</th>
                <th>Status</th>
                <th>Chunks</th>
                <th>Failure</th>
              </tr>
            </thead>
            <tbody>
              {items.map((d) => (
                <tr key={d.id}>
                  <td>{d.filename}</td>
                  <td>
                    <StatusTick status={d.status} />
                  </td>
                  <td className="mono">{d.chunk_count}</td>
                  <td className="text-[12px] text-[var(--error)]">{d.failure_reason || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>
    </div>
  );
}
