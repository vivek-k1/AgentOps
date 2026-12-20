"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useParams } from "next/navigation";
import {
  ReactFlow,
  ReactFlowProvider,
  Background,
  Controls,
  MiniMap,
  Handle,
  Position,
  addEdge,
  useEdgesState,
  useNodesState,
  useReactFlow,
  Connection,
  Node,
  Edge,
  NodeProps,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { api, wsPath } from "@/lib/api";
import { useWorkspaceId } from "@/lib/useWorkspace";

const TYPES = [
  "trigger",
  "llm_agent",
  "knowledge_retrieval",
  "tool_call",
  "condition",
  "transform",
  "approval",
  "output",
] as const;

const RULE: Record<string, string> = {
  trigger: "var(--info)",
  llm_agent: "var(--accent)",
  knowledge_retrieval: "var(--success)",
  tool_call: "var(--warning)",
  condition: "var(--text-secondary)",
  transform: "var(--text-muted)",
  approval: "var(--error)",
  output: "var(--text-primary)",
};

const TYPE_LABEL: Record<string, string> = {
  trigger: "Trigger",
  llm_agent: "Model",
  knowledge_retrieval: "Retrieve",
  tool_call: "Tool",
  condition: "Condition",
  transform: "Transform",
  approval: "Approval",
  output: "Output",
};

type GraphNode = {
  id: string;
  type: string;
  name: string;
  position: { x: number; y: number };
  data: Record<string, unknown>;
};
type GraphEdge = { id: string; source: string; target: string; label?: string | null };

function WorkflowNode({ data, selected }: NodeProps) {
  const type = String((data as { type?: string }).type || "");
  return (
    <div className={`wf-node ${selected ? "is-selected" : ""}`} style={{ borderLeftColor: RULE[type] || "var(--border-strong)" }}>
      <Handle type="target" position={Position.Left} />
      <div className="wf-node-type">{TYPE_LABEL[type] || type}</div>
      <div className="wf-node-name">{String((data as { label?: string }).label || type)}</div>
      <Handle type="source" position={Position.Right} />
    </div>
  );
}

const nodeTypes = { workflow: WorkflowNode };

function FitGraph({ nodeCount }: { nodeCount: number }) {
  const { setViewport } = useReactFlow();
  useEffect(() => {
    if (!nodeCount) return;
    const run = () => setViewport({ x: 28, y: 36, zoom: 0.82 });
    const frame = requestAnimationFrame(run);
    const later = window.setTimeout(run, 200);
    return () => {
      cancelAnimationFrame(frame);
      window.clearTimeout(later);
    };
  }, [nodeCount, setViewport]);
  return null;
}

function nodeStyle() {
  return { background: "transparent", border: "none", padding: 0, width: 188 };
}

function toFlow(graph: { nodes?: GraphNode[]; edges?: GraphEdge[] } | null): { nodes: Node[]; edges: Edge[] } {
  return {
    nodes: (graph?.nodes || []).map((n) => ({
      id: n.id,
      type: "workflow",
      position: n.position,
      data: { label: n.name, type: n.type, raw: n.data },
      style: nodeStyle(),
    })),
    edges: (graph?.edges || []).map((e) => ({
      id: e.id,
      source: e.source,
      target: e.target,
      label: e.label ?? undefined,
    })),
  };
}

export default function EditorPage() {
  const { id } = useParams<{ id: string }>();
  const ws = useWorkspaceId();
  const [lock, setLock] = useState(0);
  const [name, setName] = useState("");
  const [issues, setIssues] = useState<{ message: string; node_id?: string }[]>([]);
  const [selected, setSelected] = useState<Node | null>(null);
  const [nodes, setNodes, onNodesChange] = useNodesState([] as Node[]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([] as Edge[]);
  const [busy, setBusy] = useState<string | null>(null);

  useEffect(() => {
    if (!ws) return;
    api<{ name: string; lock_version: number; draft_graph: { nodes?: GraphNode[]; edges?: GraphEdge[] } }>(
      wsPath(ws, `/workflows/${id}`),
    ).then((wf) => {
      setName(wf.name);
      setLock(wf.lock_version);
      const f = toFlow(wf.draft_graph);
      setNodes(f.nodes);
      setEdges(f.edges);
    });
  }, [ws, id, setNodes, setEdges]);

  const graphDoc = useMemo(
    () => ({
      nodes: nodes.map((n) => ({
        id: n.id,
        type: String((n.data as { type: string }).type),
        name: String((n.data as { label: string }).label),
        position: n.position,
        data: (n.data as { raw?: Record<string, unknown> }).raw || {},
      })),
      edges: edges.map((e) => ({
        id: e.id,
        source: e.source!,
        target: e.target!,
        label: (e.label as string) || null,
      })),
    }),
    [nodes, edges],
  );

  const onConnect = useCallback(
    (c: Connection) => setEdges((eds) => addEdge({ ...c, id: `e_${Date.now()}` }, eds)),
    [setEdges],
  );

  function addNode(type: string) {
    const nid = `${type}_${Math.random().toString(36).slice(2, 7)}`;
    setNodes((ns) => [
      ...ns,
      {
        id: nid,
        type: "workflow",
        position: { x: 80 + ns.length * 24, y: 80 + ns.length * 16 },
        data: { label: TYPE_LABEL[type] || type, type, raw: type === "tool_call" ? { tool_name: "transaction_lookup" } : {} },
        style: nodeStyle(),
      },
    ]);
  }

  async function save() {
    if (!ws) return;
    const wf = await api<{ lock_version: number }>(wsPath(ws, `/workflows/${id}/draft`), {
      method: "PUT",
      body: JSON.stringify({ graph: graphDoc, lock_version: lock }),
    });
    setLock(wf.lock_version);
  }

  async function validate() {
    if (!ws) return;
    setBusy("validate");
    try {
      await save();
      const r = await api<{ valid: boolean; issues: { message: string; node_id?: string }[] }>(
        wsPath(ws, `/workflows/${id}/validate`),
        { method: "POST" },
      );
      setIssues(r.issues);
    } finally {
      setBusy(null);
    }
  }

  async function publish() {
    if (!ws) return;
    setBusy("publish");
    try {
      await save();
      await api(wsPath(ws, `/workflows/${id}/versions`), { method: "POST" });
    } finally {
      setBusy(null);
    }
  }

  async function run() {
    if (!ws) return;
    setBusy("run");
    try {
      const ex = await api<{ id: string }>(wsPath(ws, "/executions"), {
        method: "POST",
        body: JSON.stringify({
          workflow_id: id,
          input: {
            customer_id: "cust_demo_002",
            payment_attempt_id: "pay_demo_failed_002",
            message: "My card was declined on a failed payment, please refund.",
          },
        }),
      });
      window.location.href = `/executions/${ex.id}`;
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="flex h-full flex-col">
      <div className="flex h-11 items-center gap-2 border-b bg-[var(--bg-surface)] px-3">
        <input
          className="h-7 min-w-0 flex-1 bg-transparent text-[13px] font-medium outline-none"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <span className="mono text-[11px] text-[var(--text-muted)]">lock {lock}</span>
        <div className="ml-auto flex gap-2">
          <button className="btn btn-secondary btn-sm" disabled={!!busy} onClick={validate}>
            Validate
          </button>
          <button className="btn btn-secondary btn-sm" disabled={!!busy} onClick={() => save()}>
            Save
          </button>
          <button className="btn btn-secondary btn-sm" disabled={!!busy} onClick={publish}>
            Publish
          </button>
          <button className="btn btn-primary btn-sm" disabled={!!busy} onClick={run}>
            Run
          </button>
        </div>
      </div>
      {issues.length > 0 && (
        <div className="border-b px-3 py-2 text-[12px] text-[var(--error)]">
          {issues.map((i) => i.message).join(" · ")}
        </div>
      )}
      <div className="flex min-h-0 min-w-0 flex-1">
        <aside className="hidden w-[188px] shrink-0 overflow-auto border-r bg-[var(--bg-surface)] p-3 sm:block">
          <div className="mb-2 text-[11px] uppercase tracking-wide text-[var(--text-muted)]">Node library</div>
          {TYPES.map((t) => (
            <button
              key={t}
              className="mb-1 flex w-full items-center gap-2 rounded-[4px] border px-2 py-1.5 text-left text-[12px] hover:bg-[var(--bg-hover)]"
              onClick={() => addNode(t)}
            >
              <span className="h-2 w-2" style={{ background: RULE[t] }} />
              <span>{TYPE_LABEL[t]}</span>
            </button>
          ))}
        </aside>
        <div className="min-h-[320px] min-w-0 flex-1 bg-[var(--bg-app)]">
          <ReactFlowProvider>
            <ReactFlow
              nodes={nodes}
              edges={edges}
              nodeTypes={nodeTypes}
              onNodesChange={onNodesChange}
              onEdgesChange={onEdgesChange}
              onConnect={onConnect}
              onSelectionChange={(s) => setSelected(s.nodes[0] || null)}
              minZoom={0.15}
              defaultViewport={{ x: 28, y: 36, zoom: 0.82 }}
              proOptions={{ hideAttribution: true }}
              defaultEdgeOptions={{ style: { stroke: "var(--border-strong)" } }}
            >
              <FitGraph nodeCount={nodes.length} />
              <Background gap={16} color="var(--border)" />
              <MiniMap
                pannable
                zoomable
                maskColor="rgba(9,11,14,0.55)"
                nodeColor={(n) => RULE[String((n.data as { type?: string }).type)] || "#888"}
              />
              <Controls showInteractive={false} />
            </ReactFlow>
          </ReactFlowProvider>
        </div>
        <aside className="hidden w-[320px] shrink-0 overflow-auto border-l bg-[var(--bg-surface)] p-4 lg:block">
          <div className="mb-3 text-[12px] text-[var(--text-muted)]">Inspector</div>
          {selected ? (
            <div className="space-y-3 text-[12px]">
              <div>
                <div className="text-[var(--text-muted)]">Node</div>
                <div className="mono mt-1">{selected.id}</div>
              </div>
              <div>
                <div className="text-[var(--text-muted)]">Type</div>
                <div className="mt-1">{TYPE_LABEL[String((selected.data as { type: string }).type)]}</div>
              </div>
              <label className="field">
                <span className="field-label">Name</span>
                <input
                  className="input"
                  value={String((selected.data as { label: string }).label)}
                  onChange={(e) =>
                    setNodes((ns) =>
                      ns.map((n) => (n.id === selected.id ? { ...n, data: { ...n.data, label: e.target.value } } : n)),
                    )
                  }
                />
              </label>
              {(selected.data as { type: string }).type === "tool_call" && (
                <label className="field">
                  <span className="field-label">Tool</span>
                  <input
                    className="input mono"
                    defaultValue={String(((selected.data as { raw?: { tool_name?: string } }).raw || {}).tool_name || "")}
                    onBlur={(e) =>
                      setNodes((ns) =>
                        ns.map((n) =>
                          n.id === selected.id
                            ? { ...n, data: { ...n.data, raw: { ...(n.data as { raw?: object }).raw, tool_name: e.target.value } } }
                            : n,
                        ),
                      )
                    }
                  />
                </label>
              )}
            </div>
          ) : (
            <p className="text-[12px] leading-5 text-[var(--text-muted)]">
              Select a node to inspect it. Default model: test / deterministic.
            </p>
          )}
        </aside>
      </div>
    </div>
  );
}
