const colors: Record<string, string> = {
  completed: "var(--success)",
  succeeded: "var(--success)",
  running: "var(--accent)",
  queued: "var(--info)",
  awaiting_approval: "var(--warning)",
  pending: "var(--warning)",
  failed: "var(--error)",
  cancelled: "var(--text-muted)",
  timed_out: "var(--error)",
  ready: "var(--success)",
  processing: "var(--accent)",
};

export function StatusTick({ status }: { status: string }) {
  return (
    <span className="inline-flex items-center gap-2 text-[12px] text-[var(--text-secondary)]">
      <span
        className="inline-block h-2 w-2 shrink-0"
        style={{ background: colors[status] || "var(--text-muted)" }}
      />
      <span className="capitalize">{status.replaceAll("_", " ")}</span>
    </span>
  );
}
