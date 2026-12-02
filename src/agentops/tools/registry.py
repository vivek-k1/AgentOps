from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, ValidationError

from agentops.core.errors import AppError


class ToolContext(BaseModel):
    workspace_id: str
    execution_id: str
    user_id: str
    idempotency_key: str
    db: Any = None

    model_config = {"arbitrary_types_allowed": True}


@dataclass
class ToolSpec:
    name: str
    description: str
    input_model: type[BaseModel]
    output_model: type[BaseModel]
    authorization: str = "operator"
    timeout_ms: int = 15000
    retry_policy: dict = field(default_factory=lambda: {"max": 3, "backoff": 0.5})
    side_effect: str = "read_only"
    requires_approval: bool = False
    handler: Callable[[dict, ToolContext], dict] | None = None

    def validate_args(self, args: dict) -> dict:
        try:
            return self.input_model.model_validate(args).model_dump()
        except ValidationError as e:
            raise AppError("validation_error", "Invalid tool arguments", details=e.errors()) from e

    def invoke(self, args: dict, ctx: ToolContext) -> dict:
        validated = self.validate_args(args)
        assert self.handler
        result = self.handler(validated, ctx)
        return self.output_model.model_validate(result).model_dump()


REGISTRY: dict[str, ToolSpec] = {}


def register(spec: ToolSpec) -> ToolSpec:
    REGISTRY[spec.name] = spec
    return spec


def get_tool(name: str) -> ToolSpec:
    if name not in REGISTRY:
        raise AppError("not_found", f"Unknown tool {name}", 404)
    return REGISTRY[name]


def known_tool_names() -> set[str]:
    return set(REGISTRY)
