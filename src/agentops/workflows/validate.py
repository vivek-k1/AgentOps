from agentops.workflows.schema import NODE_TYPES, WorkflowGraph

MAX_NODES = 100


def validate_graph(graph: WorkflowGraph, known_tools: set[str] | None = None) -> list[dict]:
    issues: list[dict] = []
    ids = [n.id for n in graph.nodes]
    if len(graph.nodes) > MAX_NODES:
        issues.append({"code": "too_many_nodes", "message": f"Max {MAX_NODES} nodes", "severity": "error"})
    if len(ids) != len(set(ids)):
        issues.append({"code": "duplicate_node_id", "message": "Duplicate node ids", "severity": "error"})
    by_id = {n.id: n for n in graph.nodes}
    types_present = {n.type for n in graph.nodes}
    if "trigger" not in types_present:
        issues.append({"code": "missing_trigger", "message": "Graph requires a trigger node", "severity": "error"})
    if "output" not in types_present:
        issues.append({"code": "missing_output", "message": "Graph requires an output node", "severity": "error"})

    incoming: dict[str, int] = {i: 0 for i in ids}
    outgoing: dict[str, list[str]] = {i: [] for i in ids}
    for e in graph.edges:
        if e.source not in by_id or e.target not in by_id:
            issues.append(
                {
                    "code": "unknown_edge_endpoint",
                    "message": f"Edge {e.id} references unknown node",
                    "severity": "error",
                    "edge_id": e.id,
                }
            )
            continue
        if by_id[e.target].type == "trigger":
            issues.append(
                {
                    "code": "incompatible_edge",
                    "message": "Trigger cannot be a target",
                    "severity": "error",
                    "edge_id": e.id,
                }
            )
        if by_id[e.source].type == "output":
            issues.append(
                {
                    "code": "incompatible_edge",
                    "message": "Output cannot be a source",
                    "severity": "error",
                    "edge_id": e.id,
                }
            )
        incoming[e.target] = incoming.get(e.target, 0) + 1
        outgoing.setdefault(e.source, []).append(e.target)
        src = by_id[e.source]
        if src.type == "condition" and e.label not in ("true", "false", "escalate"):
            issues.append(
                {
                    "code": "condition_label",
                    "message": "Condition edges need true/false/escalate labels",
                    "severity": "error",
                    "edge_id": e.id,
                    "node_id": src.id,
                }
            )

    for n in graph.nodes:
        if n.type not in NODE_TYPES:
            issues.append({"code": "unknown_type", "node_id": n.id, "message": n.type, "severity": "error"})
        if n.type != "trigger" and incoming.get(n.id, 0) == 0:
            issues.append(
                {
                    "code": "disconnected",
                    "node_id": n.id,
                    "message": "Node is not reachable from trigger",
                    "severity": "error",
                }
            )
        if n.type == "tool_call":
            tool = n.data.get("tool_name")
            if not tool:
                issues.append({"code": "missing_tool", "node_id": n.id, "message": "tool_name required", "severity": "error"})
            elif known_tools is not None and tool not in known_tools:
                issues.append({"code": "unknown_tool", "node_id": n.id, "message": tool, "severity": "error"})
        if n.type == "llm_agent" and not n.data.get("output_schema") and not n.data.get("purpose"):
            issues.append(
                {
                    "code": "missing_schema",
                    "node_id": n.id,
                    "message": "llm_agent needs purpose or output_schema",
                    "severity": "error",
                }
            )

    # Cycle detection (DFS)
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {i: WHITE for i in ids}

    def dfs(u: str) -> bool:
        color[u] = GRAY
        for v in outgoing.get(u, []):
            if v not in color:
                continue
            if color[v] == GRAY:
                return True
            if color[v] == WHITE and dfs(v):
                return True
        color[u] = BLACK
        return False

    for i in ids:
        if color[i] == WHITE and dfs(i):
            issues.append({"code": "cycle", "message": "Unsupported cycle in graph", "severity": "error"})
            break

    # Reachability from trigger
    triggers = [n.id for n in graph.nodes if n.type == "trigger"]
    seen: set[str] = set()

    def walk(u: str) -> None:
        if u in seen:
            return
        seen.add(u)
        for v in outgoing.get(u, []):
            walk(v)

    for t in triggers:
        walk(t)
    for n in graph.nodes:
        if n.type != "trigger" and n.id not in seen:
            issues.append(
                {
                    "code": "disconnected",
                    "node_id": n.id,
                    "message": "Not reachable from trigger",
                    "severity": "error",
                }
            )

    return issues
