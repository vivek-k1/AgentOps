"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useParams } from "next/navigation";
import {
  ReactFlow,
  ReactFlowProvider,
  Background,
  Controls,
  MiniMap,
  addEdge,
  useEdgesState,
  useNodesState,
  useReactFlow,
  Connection,
  Node,
  Edge,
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

type GraphNode = {
  id: string;
  type: string;
  name: string;
  position: { x: number; y: number };
  data: Record<string, unknown>;
};
type GraphEdge = { id: string; source: string; target: string; label?: string | null };

function FitGraph({ nodeCount }: { nodeCount: number }) {
  const { fitView } = useReactFlow();
  useEffect(() => {
    if (!nodeCount) return;
    const run = () => fitView({ padding: 0.18, minZoom: 0.15, maxZoom: 1 });
    const frame = requestAnimationFrame(run);
    const later = window.setTimeout(run, 200);
    return () => {
      cancelAnimationFrame(frame);
      window.clearTimeout(later);
    };
  }, [nodeCount, fitView]);
  return null;
}

function toFlow(graph: { nodes?: GraphNode[]; edges?: GraphEdge[] } | null): { nodes: Node[]; edges: Edge[] } {
  return {
    nodes: (graph?.nodes || []).map((n) => ({
      id: n.id,
      position: n.position,
      data: { label: n.name, type: n.type, raw: n.data },
      style: {
        borderLeft: `3px solid ${RULE[n.type] || "#888"}`,
        borderRadius: 6,
        background: "var(--bg-elevated)",
        color: "var(--text-primary)",
        border: "1px solid var(--border)",
        width: 180,
        fontSize: 13,
      },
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
        position: { x: 80 + ns.length * 24, y: 80 + ns.length * 16 },
        data: { label: type, type, raw: type === "tool_call" ? { tool_name: "transaction_lookup" } : {} },
        style: {
          borderLeft: `3px solid ${RULE[type]}`,
          borderRadius: 6,
          background: "var(--bg-elevated)",
          width: 180,
        },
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
    await save();
    const r = await api<{ valid: boolean; issues: { message: string; node_id?: string }[] }>(
      wsPath(ws, `/workflows/${id}/validate`),
      { method: "POST" },
    );
    setIssues(r.issues);
  }

  async function publish() {
    if (!ws) return;
    await save();
    await api(wsPath(ws, `/workflows/${id}/versions`), { method: "POST" });
  }

  async function run() {
    if (!ws) return;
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
  }

  return (
    <div className="flex h-full flex-col">
      <div className="flex h-10 items-center gap-2 border-b bg-[var(--bg-surface)] px-3">
        <input className="h-7 bg-transparent text-[13px] font-medium" value={name} onChange={(e) => setName(e.target.value)} />
        <span className="font-mono text-[11px] text-[var(--text-muted)]">lock {lock}</span>
        <div className="ml-auto flex gap-2">
          <button className="h-7 rounded-[4px] border px-2" onClick={validate}>
            Validate
          </button>
          <button className="h-7 rounded-[4px] border px-2" onClick={save}>
            Save
          </button>
          <button className="h-7 rounded-[4px] border px-2" onClick={publish}>
            Publish
          </button>
          <button className="h-7 rounded-[4px] bg-[var(--accent)] px-2 text-white" onClick={run}>
            Run
          </button>
        </div>
      </div>
      {issues.length > 0 && (
        <div className="border-b px-3 py-1 text-[12px] text-[var(--error)]">
          {issues.map((i) => i.message).join(" · ")}
        </div>
      )}
      <div className="flex min-h-0 min-w-0 flex-1">
        <aside className="hidden w-[220px] shrink-0 overflow-auto border-r bg-[var(--bg-surface)] p-2 md:block">
          <div className="mb-2 text-[11px] uppercase text-[var(--text-muted)]">Node library</div>
          {TYPES.map((t) => (
            <button
              key={t}
              className="mb-1 block w-full rounded-[4px] border px-2 py-1 text-left text-[12px]"
              onClick={() => addNode(t)}
            >
              {t}
            </button>
          ))}
        </aside>
        <div className="min-h-[320px] min-w-0 flex-1 bg-[var(--bg-app)]">
          <ReactFlowProvider>
            <ReactFlow
              nodes={nodes}
              edges={edges}
              onNodesChange={onNodesChange}
              onEdgesChange={onEdgesChange}
              onConnect={onConnect}
              onSelectionChange={(s) => setSelected(s.nodes[0] || null)}
              minZoom={0.15}
              fitView
              fitViewOptions={{ padding: 0.18, minZoom: 0.15 }}
            >
              <FitGraph nodeCount={nodes.length} />
              <Background gap={16} />
              <MiniMap />
              <Controls />
            </ReactFlow>
          </ReactFlowProvider>
        </div>
        <aside className="hidden w-[320px] shrink-0 overflow-auto border-l bg-[var(--bg-surface)] p-3 lg:block">
          <div className="mb-2 text-[12px] text-[var(--text-muted)]">Inspector</div>
          {selected ? (
            <div className="space-y-2 text-[12px]">
              <div className="font-mono">{selected.id}</div>
              <div>{String((selected.data as { type: string }).type)}</div>
              <label className="block text-[var(--text-muted)]">Name</label>
              <input
                className="h-8 w-full rounded-[4px] border bg-transparent px-2"
                value={String((selected.data as { label: string }).label)}
                onChange={(e) =>
                  setNodes((ns) =>
                    ns.map((n) => (n.id === selected.id ? { ...n, data: { ...n.data, label: e.target.value } } : n)),
                  )
                }
              />
              {(selected.data as { type: string }).type === "tool_call" && (
                <>
                  <label className="block text-[var(--text-muted)]">Tool</label>
                  <input
                    className="h-8 w-full rounded-[4px] border bg-transparent px-2 font-mono"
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
                </>
              )}
            </div>
          ) : (
            <p className="text-[12px] text-[var(--text-muted)]">Select a node. Model default: test / deterministic.</p>
          )}
        </aside>
      </div>
    </div>
  );
}
