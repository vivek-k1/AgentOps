"""Load encrypted provider keys from Postgres and overlay them onto process settings."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from agentops.core.config import settings
from agentops.core.secrets import decrypt_secret, encrypt_secret, secret_hint
from agentops.db.models import ProviderCredential

PROVIDERS = ("openai", "anthropic", "openrouter")

_ENV = {
    "openai": settings.openai_api_key,
    "anthropic": settings.anthropic_api_key,
    "openrouter": settings.openrouter_api_key,
}


def apply_stored_credentials(db: Session) -> None:
    rows = {r.provider: r for r in db.scalars(select(ProviderCredential)).all()}
    settings.openai_api_key = _resolve("openai", rows)
    settings.anthropic_api_key = _resolve("anthropic", rows)
    settings.openrouter_api_key = _resolve("openrouter", rows)


def credential_status(db: Session) -> dict:
    apply_stored_credentials(db)
    rows = {r.provider: r for r in db.scalars(select(ProviderCredential)).all()}
    items = []
    for provider, label in (
        ("openai", "GPT / OpenAI"),
        ("anthropic", "Claude / Anthropic"),
        ("openrouter", "OpenRouter"),
    ):
        stored = rows.get(provider)
        env_set = bool(_ENV[provider])
        configured = bool(
            {
                "openai": settings.openai_api_key,
                "anthropic": settings.anthropic_api_key,
                "openrouter": settings.openrouter_api_key,
            }[provider]
        )
        items.append(
            {
                "id": provider,
                "label": label,
                "configured": configured,
                "source": "stored" if stored else ("environment" if env_set else None),
                "hint": stored.hint if stored else ("env" if env_set else None),
            }
        )
    return {"items": items}


def save_credentials(db: Session, updates: dict[str, str | None], user_id) -> dict:
    for provider, value in updates.items():
        if provider not in PROVIDERS:
            continue
        if value is None:
            continue
        cleaned = value.strip()
        existing = db.get(ProviderCredential, provider)
        if cleaned == "":
            if existing:
                db.delete(existing)
            continue
        if existing is None:
            db.add(
                ProviderCredential(
                    provider=provider,
                    ciphertext=encrypt_secret(cleaned),
                    hint=secret_hint(cleaned),
                    updated_by=user_id,
                )
            )
        else:
            existing.ciphertext = encrypt_secret(cleaned)
            existing.hint = secret_hint(cleaned)
            existing.updated_by = user_id
    db.flush()
    apply_stored_credentials(db)
    return credential_status(db)


def _resolve(provider: str, rows: dict) -> str:
    row = rows.get(provider)
    if row is not None:
        return decrypt_secret(row.ciphertext)
    return _ENV[provider]
