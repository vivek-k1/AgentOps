from agentops.core.config import settings
from agentops.core.errors import AppError
from agentops.providers.base import LLMProvider
from agentops.providers.test_provider import TestProvider


def get_provider(name: str | None = None) -> LLMProvider:
    name = (name or "test").lower()
    if name in ("test", "deterministic"):
        if settings.app_env == "production" and not settings.allow_test_provider:
            raise AppError("provider_capability_mismatch", "Test provider is not allowed in production", 400)
        return TestProvider()
    if name == "anthropic":
        from agentops.providers.remote import AnthropicProvider

        return AnthropicProvider()
    if name == "openai":
        from agentops.providers.remote import OpenAIProvider

        return OpenAIProvider()
    if name == "gemini":
        from agentops.providers.remote import GeminiProvider

        return GeminiProvider()
    if name in ("openai_compatible", "local"):
        from agentops.providers.remote import OpenAICompatibleProvider

        return OpenAICompatibleProvider()
    if name == "openrouter":
        from agentops.providers.remote import OpenRouterProvider

        return OpenRouterProvider()
    raise AppError("validation_error", f"Unknown provider {name}")


def configured_providers() -> list[dict]:
    items = [{"id": "test", "label": "test / deterministic", "configured": True}]
    if settings.anthropic_api_key:
        items.append({"id": "anthropic", "label": "Anthropic", "configured": True})
    else:
        items.append({"id": "anthropic", "label": "Anthropic", "configured": False})
    items.append({"id": "openai", "label": "OpenAI", "configured": bool(settings.openai_api_key)})
    items.append({"id": "gemini", "label": "Gemini", "configured": bool(settings.gemini_api_key)})
    items.append({"id": "openrouter", "label": "OpenRouter", "configured": bool(settings.openrouter_api_key)})
    items.append(
        {
            "id": "openai_compatible",
            "label": "OpenAI-compatible",
            "configured": bool(settings.openai_compatible_base_url),
        }
    )
    return items
