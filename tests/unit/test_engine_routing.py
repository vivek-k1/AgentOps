from agentops.orchestration.engine import _pick_next
from agentops.workflows.flagship import FLAGSHIP_GRAPH
from agentops.workflows.schema import WorkflowGraph


def test_approval_resume_routes_approved_and_rejected():
    graph = WorkflowGraph.model_validate(FLAGSHIP_GRAPH)
    assert _pick_next(graph, "human_approval", {"_branch": "approved"}) == "sandbox_refund"
    assert _pick_next(graph, "human_approval", {"_branch": "rejected"}) == "draft_response"


def test_transform_escalate_uses_labeled_edge():
    graph = WorkflowGraph.model_validate(FLAGSHIP_GRAPH)
    assert _pick_next(graph, "validate_transaction", {"_branch": "escalate"}) == "output_escalate"
    assert _pick_next(graph, "validate_transaction", {"_branch": "true"}) == "propose_resolution"
