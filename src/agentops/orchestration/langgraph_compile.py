"""Compile a published workflow graph into a LangGraph StateGraph.

The durable runner in engine.py remains the production executor so approval
interrupts do not hold a worker. This compile path is used for unit tests
and documents the LangGraph mapping of node types.
"""

from __future__ import annotations

from collections import defaultdict
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from agentops.workflows.schema import WorkflowGraph


class GraphState(TypedDict, total=False):
    input: dict
    classification: dict
    retrieval: list
    transaction: dict
    proposed_action: dict
    approval: dict
    output: dict
    _branch: str
    _visited: list


def compile_workflow(graph: WorkflowGraph):
    builder = StateGraph(GraphState)

    def make_passthrough(node_id: str):
        def _fn(state: GraphState) -> GraphState:
            visited = list(state.get("_visited") or []) + [node_id]
            return {**state, "_visited": visited}

        _fn.__name__ = f"node_{node_id}"
        return _fn

    for node in graph.nodes:
        builder.add_node(node.id, make_passthrough(node.id))
    trigger = next(n.id for n in graph.nodes if n.type == "trigger")
    builder.add_edge(START, trigger)

    outgoing: dict[str, list] = defaultdict(list)
    for edge in graph.edges:
        outgoing[edge.source].append(edge)

    outputs = {n.id for n in graph.nodes if n.type == "output"}
    for src, eds in outgoing.items():
        if len(eds) == 1:
            builder.add_edge(src, eds[0].target)
        else:
            default = eds[0].target

            def router(state: GraphState, _eds=eds, _default=default) -> str:
                b = state.get("_branch")
                for e in _eds:
                    if e.label == b:
                        return e.target
                return _default

            builder.add_conditional_edges(src, router, {e.target: e.target for e in eds})

    for oid in outputs:
        builder.add_edge(oid, END)
    return builder.compile()
