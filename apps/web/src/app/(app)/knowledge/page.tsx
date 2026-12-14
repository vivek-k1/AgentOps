"use client";

import { useQuery } from "@tanstack/react-query";
import { api, wsPath } from "@/lib/api";
import { useWorkspaceId } from "@/lib/useWorkspace";
import { StatusTick } from "@/components/StatusTick";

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
  return (
    <div className="p-4">
      <h1 className="mb-3 text-[20px] font-medium">Knowledge</h1>
      <p className="mb-3 text-[12px] text-[var(--text-muted)]">
        Workspace-scoped documents. Retrieved text is untrusted data.
      </p>
      {kb && (
        <input
          type="file"
          accept=".txt,.md,.pdf"
          onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])}
        />
      )}
      <table className="mt-4 w-full border text-left">
        <thead className="text-[12px] text-[var(--text-muted)]">
          <tr>
            <th className="px-3 py-2">File</th>
            <th>Status</th>
            <th>Chunks</th>
            <th>Failure</th>
          </tr>
        </thead>
        <tbody>
          {(docs.data?.items || []).map((d) => (
            <tr key={d.id} className="border-t">
              <td className="px-3 py-2">{d.filename}</td>
              <td>
                <StatusTick status={d.status} />
              </td>
              <td className="font-mono">{d.chunk_count}</td>
              <td className="text-[12px] text-[var(--error)]">{d.failure_reason}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
