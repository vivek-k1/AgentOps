"use client";

import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { api, wsPath } from "@/lib/api";
import { useWorkspaceId } from "@/lib/useWorkspace";
import { StatusTick } from "@/components/StatusTick";

export default function ExecutionDetailPage() {
  const { id } = useParams<{ id: string }>();
  const ws = useWorkspaceId();
  const q = useQuery({
    queryKey: ["execution", ws, id],
    enabled: !!ws,
    refetchInterval: 1500,
    queryFn: () => api<Record<string, unknown>>(wsPath(ws!, `/executions/${id}`)),
  });
  const ev = useQuery({
    queryKey: ["events", ws, id],
    enabled: !!ws,
    refetchInterval: 1500,
    queryFn: () => api<{ items: { sequence: number; event_type: string; payload: unknown; created_at: string }[] }>(
      wsPath(ws!, `/executions/${id}/events/history`),
    ),
  });
  const d = q.data;
  if (!d) return <div className="p-4 text-[var(--text-muted)]">Loading…</div>;
  const steps = (d.steps as { id: string; node_id: string; node_type: string; status: string; duration_ms: number; output: unknown; error: unknown }[]) || [];
  return (
    <div className="flex h-full flex-col">
      <div className="border-b px-4 py-3">
        <div className="font-mono text-[12px] text-[var(--text-muted)]">{String(d.id)}</div>
        <div className="mt-1 flex gap-4">
          <StatusTick status={String(d.status)} />
          <span className="font-mono text-[12px]">
            tokens {String(d.total_input_tokens)}/{String(d.total_output_tokens)}
          </span>
        </div>
      </div>
      <div className="grid min-h-0 flex-1 grid-cols-1 lg:grid-cols-12">
        <div className="overflow-auto border-b p-3 lg:col-span-5 lg:border-b-0 lg:border-r">
          <div className="mb-2 text-[12px] text-[var(--text-muted)]">Timeline</div>
          {(ev.data?.items || []).map((e) => (
            <div key={e.sequence} className="mb-2 border-l-2 pl-2">
              <div className="font-mono text-[11px] text-[var(--text-muted)]">
                {e.sequence} {e.event_type}
              </div>
              <pre className="whitespace-pre-wrap font-mono text-[11px] text-[var(--text-secondary)]">
                {JSON.stringify(e.payload, null, 2)}
              </pre>
            </div>
          ))}
        </div>
        <div className="overflow-auto border-b p-3 lg:col-span-4 lg:border-b-0 lg:border-r">
          <div className="mb-2 text-[12px] text-[var(--text-muted)]">Steps</div>
          {steps.map((s) => (
            <div key={s.id} className="mb-2 border p-2">
              <div className="flex justify-between">
                <span className="font-mono text-[12px]">{s.node_id}</span>
                <StatusTick status={s.status} />
              </div>
              <div className="text-[11px] text-[var(--text-muted)]">
                {s.node_type} · {s.duration_ms}ms
              </div>
            </div>
          ))}
        </div>
        <div className="overflow-auto p-3 lg:col-span-3">
          <div className="mb-2 text-[12px] text-[var(--text-muted)]">Output</div>
          <pre className="whitespace-pre-wrap font-mono text-[11px]">{JSON.stringify(d.output || d.error, null, 2)}</pre>
        </div>
      </div>
    </div>
  );
}
