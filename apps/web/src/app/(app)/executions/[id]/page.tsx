"use client";

import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { api, wsPath } from "@/lib/api";
import { formatDuration, formatWhen } from "@/lib/format";
import { useWorkspaceId } from "@/lib/useWorkspace";
import { StatusTick } from "@/components/StatusTick";
import { EmptyState, JsonBlock } from "@/components/ui";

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
  if (!d) return <div className="page text-[var(--text-muted)]">Loading execution…</div>;
  const steps = (d.steps as { id: string; node_id: string; node_type: string; status: string; duration_ms: number; output: unknown; error: unknown }[]) || [];
  return (
    <div className="flex h-full flex-col">
      <div className="border-b bg-[var(--bg-surface)] px-5 py-3">
        <div className="mono text-[12px] text-[var(--text-muted)]">{String(d.id)}</div>
        <div className="mt-2 flex flex-wrap items-center gap-4">
          <StatusTick status={String(d.status)} />
          <span className="mono text-[12px] text-[var(--text-secondary)]">
            tokens {String(d.total_input_tokens)}/{String(d.total_output_tokens)}
          </span>
          {d.created_at ? (
            <span className="text-[12px] text-[var(--text-muted)]">{formatWhen(String(d.created_at))}</span>
          ) : null}
        </div>
      </div>
      <div className="grid min-h-0 flex-1 grid-cols-1 lg:grid-cols-12">
        <div className="overflow-auto border-b p-4 lg:col-span-5 lg:border-b-0 lg:border-r">
          <div className="mb-3 text-[12px] text-[var(--text-muted)]">Timeline</div>
          {(ev.data?.items || []).length === 0 ? (
            <EmptyState>No events yet.</EmptyState>
          ) : (
            (ev.data?.items || []).map((e) => (
              <div key={e.sequence} className="relative mb-3 border-l border-[var(--border-strong)] pl-3">
                <div className="mono text-[11px] text-[var(--text-muted)]">
                  {e.sequence} · {e.event_type} · {formatWhen(e.created_at)}
                </div>
                <JsonBlock value={e.payload} />
              </div>
            ))
          )}
        </div>
        <div className="overflow-auto border-b p-4 lg:col-span-4 lg:border-b-0 lg:border-r">
          <div className="mb-3 text-[12px] text-[var(--text-muted)]">Steps</div>
          {steps.length === 0 ? (
            <EmptyState>No steps recorded.</EmptyState>
          ) : (
            steps.map((s) => (
              <div key={s.id} className="mb-2 border bg-[var(--bg-surface)] p-3">
                <div className="flex justify-between gap-2">
                  <span className="mono text-[12px]">{s.node_id}</span>
                  <StatusTick status={s.status} />
                </div>
                <div className="mt-1 text-[11px] text-[var(--text-muted)]">
                  {s.node_type} · {formatDuration(s.duration_ms)}
                </div>
              </div>
            ))
          )}
        </div>
        <div className="overflow-auto p-4 lg:col-span-3">
          <div className="mb-3 text-[12px] text-[var(--text-muted)]">Output</div>
          <JsonBlock value={d.output || d.error || {}} />
        </div>
      </div>
    </div>
  );
}
