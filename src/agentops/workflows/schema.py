from typing import Any, Literal

from pydantic import BaseModel, Field

NODE_TYPES = (
    "trigger",
    "llm_agent",
    "knowledge_retrieval",
    "tool_call",
    "condition",
    "transform",
    "approval",
    "output",
)


class GraphNode(BaseModel):
    id: str
    type: Literal[
        "trigger",
        "llm_agent",
        "knowledge_retrieval",
        "tool_call",
        "condition",
        "transform",
        "approval",
        "output",
    ]
    name: str
    position: dict[str, float] = Field(default_factory=lambda: {"x": 0, "y": 0})
    data: dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    source_handle: str | None = None
    label: str | None = None


class WorkflowGraph(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    knowledge_base_id: str | None = None
    model_config_default: dict[str, Any] = Field(default_factory=dict)
