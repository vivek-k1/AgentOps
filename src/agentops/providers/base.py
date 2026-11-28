from typing import Any, Literal

from pydantic import BaseModel, Field


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class Usage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0


class CompletionRequest(BaseModel):
    purpose: Literal["agent", "judge"] = "agent"
    messages: list[Message]
    output_schema: dict[str, Any] = Field(default_factory=dict)
    temperature: float = 0
    max_output_tokens: int = 1024
    timeout_s: float = 30
    metadata: dict[str, Any] = Field(default_factory=dict)
    node_id: str = ""


class CompletionResult(BaseModel):
    structured: dict[str, Any]
    usage: Usage
    model: str
    provider: str
    finish_reason: str = "stop"


class LLMProvider:
    name = "base"

    def complete(self, request: CompletionRequest) -> CompletionResult:
        raise NotImplementedError
