from agentops.workflows.flagship import FLAGSHIP_GRAPH
from agentops.workflows.schema import WorkflowGraph
from agentops.workflows.validate import validate_graph


def test_flagship_graph_valid():
    g = WorkflowGraph.model_validate(FLAGSHIP_GRAPH)
    issues = validate_graph(g, {"transaction_lookup", "sandbox_refund_execute"})
    errors = [i for i in issues if i["severity"] == "error"]
    assert errors == []


def test_cycle_detected():
    g = WorkflowGraph.model_validate(
        {
            "nodes": [
                {"id": "t", "type": "trigger", "name": "t", "position": {"x": 0, "y": 0}, "data": {}},
                {"id": "a", "type": "transform", "name": "a", "position": {"x": 0, "y": 0}, "data": {}},
                {"id": "o", "type": "output", "name": "o", "position": {"x": 0, "y": 0}, "data": {}},
            ],
            "edges": [
                {"id": "1", "source": "t", "target": "a"},
                {"id": "2", "source": "a", "target": "a"},
                {"id": "3", "source": "a", "target": "o"},
            ],
        }
    )
    codes = {i["code"] for i in validate_graph(g)}
    assert "cycle" in codes


def test_missing_tool():
    g = WorkflowGraph.model_validate(
        {
            "nodes": [
                {"id": "t", "type": "trigger", "name": "t", "position": {"x": 0, "y": 0}, "data": {}},
                {
                    "id": "x",
                    "type": "tool_call",
                    "name": "x",
                    "position": {"x": 0, "y": 0},
                    "data": {},
                },
                {"id": "o", "type": "output", "name": "o", "position": {"x": 0, "y": 0}, "data": {}},
            ],
            "edges": [
                {"id": "1", "source": "t", "target": "x"},
                {"id": "2", "source": "x", "target": "o"},
            ],
        }
    )
    codes = {i["code"] for i in validate_graph(g, set())}
    assert "missing_tool" in codes


def test_too_many_nodes():
    nodes = [{"id": "t", "type": "trigger", "name": "t", "position": {"x": 0, "y": 0}, "data": {}}]
    nodes += [
        {"id": f"n{i}", "type": "transform", "name": "n", "position": {"x": 0, "y": 0}, "data": {}}
        for i in range(101)
    ]
    nodes.append({"id": "o", "type": "output", "name": "o", "position": {"x": 0, "y": 0}, "data": {}})
    g = WorkflowGraph.model_validate({"nodes": nodes, "edges": []})
    assert any(i["code"] == "too_many_nodes" for i in validate_graph(g))
