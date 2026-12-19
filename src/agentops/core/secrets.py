"""Encrypt provider credentials at rest. Keys never leave the API process in plaintext except to providers."""

from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from agentops.core.config import settings


def _fernet() -> Fernet:
    digest = hashlib.sha256(settings.app_secret_key.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_secret(value: str) -> str:
    return _fernet().encrypt(value.encode("utf-8")).decode("ascii")


def decrypt_secret(token: str) -> str:
    try:
        return _fernet().decrypt(token.encode("ascii")).decode("utf-8")
    except InvalidToken as e:
        raise ValueError("stored credential could not be decrypted") from e


def secret_hint(value: str) -> str:
    cleaned = value.strip()
    if len(cleaned) <= 4:
        return "••••"
    return cleaned[-4:]
