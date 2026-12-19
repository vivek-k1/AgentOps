"""Optional live providers. Imported only when keys exist. Fail closed if SDK missing."""

from __future__ import annotations

import json
import time

from agentops.core.config import settings
from agentops.core.errors import AppError
from agentops.providers.base import CompletionRequest, CompletionResult, LLMProvider, Usage


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def complete(self, request: CompletionRequest) -> CompletionResult:
        if not settings.anthropic_api_key:
            raise AppError("provider_unavailable", "Anthropic is not configured", 503)
        try:
            import anthropic
        except ImportError as e:
            raise AppError("provider_unavailable", "anthropic SDK not installed", 503) from e
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        t0 = time.perf_counter()
        sys = "\n".join(m.content for m in request.messages if m.role == "system")
        user = "\n".join(m.content for m in request.messages if m.role != "system")
        msg = client.messages.create(
            model="claude-3-5-haiku-latest",
            max_tokens=request.max_output_tokens,
            temperature=request.temperature,
            system=sys or "Return JSON only matching the requested schema.",
            messages=[{"role": "user", "content": user + "\nRespond with JSON only."}],
        )
        text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        structured = _parse_json(text)
        usage = Usage(
            input_tokens=getattr(msg.usage, "input_tokens", 0),
            output_tokens=getattr(msg.usage, "output_tokens", 0),
            latency_ms=int((time.perf_counter() - t0) * 1000),
        )
        return CompletionResult(
            structured=structured, usage=usage, model=msg.model, provider="anthropic"
        )


class OpenAIProvider(LLMProvider):
    name = "openai"

    def complete(self, request: CompletionRequest) -> CompletionResult:
        if not settings.openai_api_key:
            raise AppError("provider_unavailable", "OpenAI is not configured", 503)
        try:
            from openai import OpenAI
        except ImportError as e:
            raise AppError("provider_unavailable", "openai SDK not installed", 503) from e
        client = OpenAI(api_key=settings.openai_api_key)
        t0 = time.perf_counter()
        messages = [{"role": m.role, "content": m.content} for m in request.messages]
        messages.append({"role": "system", "content": "Respond with JSON only."})
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=request.temperature,
            max_tokens=request.max_output_tokens,
            response_format={"type": "json_object"},
        )
        structured = _parse_json(resp.choices[0].message.content or "{}")
        u = resp.usage
        return CompletionResult(
            structured=structured,
            usage=Usage(
                input_tokens=getattr(u, "prompt_tokens", 0),
                output_tokens=getattr(u, "completion_tokens", 0),
                latency_ms=int((time.perf_counter() - t0) * 1000),
            ),
            model=resp.model,
            provider="openai",
        )


class GeminiProvider(LLMProvider):
    name = "gemini"

    def complete(self, request: CompletionRequest) -> CompletionResult:
        if not settings.gemini_api_key:
            raise AppError("provider_unavailable", "Gemini is not configured", 503)
        raise AppError("provider_unavailable", "Gemini adapter requires google-generativeai extra", 503)


class OpenAICompatibleProvider(OpenAIProvider):
    name = "openai_compatible"

    def complete(self, request: CompletionRequest) -> CompletionResult:
        if not settings.openai_compatible_base_url:
            raise AppError("provider_unavailable", "OpenAI-compatible endpoint is not configured", 503)
        try:
            from openai import OpenAI
        except ImportError as e:
            raise AppError("provider_unavailable", "openai SDK not installed", 503) from e
        client = OpenAI(
            api_key=settings.openai_compatible_api_key or "local",
            base_url=settings.openai_compatible_base_url,
        )
        t0 = time.perf_counter()
        messages = [{"role": m.role, "content": m.content} for m in request.messages]
        resp = client.chat.completions.create(
            model="local",
            messages=messages,
            temperature=request.temperature,
            max_tokens=request.max_output_tokens,
        )
        structured = _parse_json(resp.choices[0].message.content or "{}")
        return CompletionResult(
            structured=structured,
            usage=Usage(latency_ms=int((time.perf_counter() - t0) * 1000)),
            model="local",
            provider="openai_compatible",
        )


class OpenRouterProvider(LLMProvider):
    name = "openrouter"

    def complete(self, request: CompletionRequest) -> CompletionResult:
        if not settings.openrouter_api_key:
            raise AppError("provider_unavailable", "OpenRouter is not configured", 503)
        try:
            from openai import OpenAI
        except ImportError as e:
            raise AppError("provider_unavailable", "openai SDK not installed", 503) from e
        client = OpenAI(api_key=settings.openrouter_api_key, base_url="https://openrouter.ai/api/v1")
        t0 = time.perf_counter()
        messages = [{"role": m.role, "content": m.content} for m in request.messages]
        messages.append({"role": "system", "content": "Respond with JSON only."})
        resp = client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=messages,
            temperature=request.temperature,
            max_tokens=request.max_output_tokens,
        )
        structured = _parse_json(resp.choices[0].message.content or "{}")
        u = resp.usage
        return CompletionResult(
            structured=structured,
            usage=Usage(
                input_tokens=getattr(u, "prompt_tokens", 0) or 0,
                output_tokens=getattr(u, "completion_tokens", 0) or 0,
                latency_ms=int((time.perf_counter() - t0) * 1000),
            ),
            model=resp.model or "openai/gpt-4o-mini",
            provider="openrouter",
        )


def _parse_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else {"value": data}
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start : end + 1])
        raise AppError("unprocessable", "Model did not return JSON") from None
